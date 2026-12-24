#include <M5EPD.h>
#include <M5UnitUnified.h>
#include <M5UnitUnifiedNFC.h>
#include <M5UnitUnifiedRFID.h>
#include <vector>
#include <string>

// A single local demonstration job. No network, tag writes or production permissions.
m5::unit::UnitUnified units;
m5::unit::UnitRFID2 reader;
m5::nfc::NFCLayerA layer{reader};
M5EPD_Canvas panel(&M5.EPD);
std::string paired, candidate, lastView;
bool held=false, ready=false, useSwitch=false;
uint32_t lastRead=0;
bool switchClosed(){
    bool a=!digitalRead(26);
    delay(25);
    return a && !digitalRead(26);
}
void view(const char *title, const char *detail, std::string uid=""){
    std::string key=std::string(title)+detail+uid;
    if(key==lastView) return;
    lastView=key;
    Serial.printf("BAY1 | %s | %s | %s\n",title,detail,uid.c_str());
    panel.fillCanvas(0);
    panel.setTextColor(15);
    panel.setTextSize(3);
    panel.drawString(useSwitch?"BAY 1    LOCAL TEST    SWITCH":"BAY 1    LOCAL TEST    RFID",16,12);
    panel.setTextSize(5);
    panel.drawString(title,16,62);
    panel.setTextSize(3);
    panel.drawString(detail,16,130);
    panel.setTextSize(2);
    panel.drawString(uid.empty()?"OpenFACT   /   offline":uid.c_str(),16,184);
    panel.pushCanvas(0,0,UPDATE_MODE_DU4);
}
bool connected(){
    Wire.beginTransmission(0x28);
    return Wire.endTransmission()==0;
}
void setup(){
    // Leave touch and the internal I2C bus off. Use Wire solely on external Port A.
    M5.begin(false,false,true,false,false);
    M5.EPD.SetRotation(90);
    M5.EPD.Clear(true);
    if(!panel.createCanvas(540,224)){
        Serial.println("Canvas allocation failed");while(true)delay(1000);
    }
    pinMode(26,INPUT_PULLUP);
    ready=Wire.begin(25,32,100000) && connected() && units.add(reader,Wire) && units.begin();
    if(!ready) view("READER ERROR","Check A cable, then reset");
    else view("NO TAG","Present one Type A tag");
}
void loop(){
    delay(110);
    if(!ready) return;
    M5.update();
    bool press=M5.BtnP.wasPressed();
    int cmd=Serial.read();
    if(cmd=='s'){useSwitch=true;lastView.clear();}
    if(cmd=='x'){paired.clear();held=false;lastView.clear();}
    if(!connected()){
        ready=false;view("READER ERROR","Check A cable, then reset");return;
    }
    units.update();
    std::vector<m5::nfc::a::PICC> tags;
    std::string uid;
    bool seen=layer.detect(tags);
    if(seen){
        if(tags.size()==1 && layer.identify(tags.front())) uid=tags.front().uidAsString().c_str();
        layer.deactivate();
    }
    bool closed=useSwitch && switchClosed();
    if(uid.empty()){
        candidate.clear();
        if(seen) view("CHECK","Use one readable tag");
        else if(millis()-lastRead>=1200){
            if(closed) view("CHECK","Occupied, no readable tag");
            else if(useSwitch) view("EMPTY","Switch open, no tag");
            else view("NO TAG","Present one Type A tag");
        }
        return;
    }
    lastRead=millis();
    if(uid!=candidate){candidate=uid;view("READING","Keep clipboard still");return;}
    if(useSwitch && !closed){view("CHECK","Tag but switch open");return;}
    if(paired.empty() && (press||cmd=='p')) paired=uid;
    else if(uid==paired && (press||cmd=='h')) held=true;
    if(paired!=uid) view("UNPAIRED",paired.empty()?"Press wheel to pair 14283":"Different tag. Check job.",uid);
    else if(held) view("CHECK 14283","Scan ticket to investigate",uid);
    else view("JOB 14283","Press wheel to simulate hold",uid);
}
