#include <Wire.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <M5UnitUnified.h>
#include <M5UnitUnifiedNFC.h>
#include <M5UnitUnifiedRFID.h>
#include <vector>
#if __has_include("dock_wifi.h")
#include "dock_wifi.h"
#else
#define DOCK_SSID ""
#define DOCK_PASS ""
#endif
constexpr int bay=1;
static_assert(bay>=1 && bay<=5,"Invalid bay");
m5::unit::UnitUnified units;
m5::unit::UnitRFID2 reader;
m5::nfc::NFCLayerA layer{reader};
WiFiUDP udp;
bool ready=false;
std::string stable="CHECK",candidate;
uint32_t lastSeen=0,lastSent=0;
void setup(){
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  if(strlen(DOCK_SSID)) WiFi.begin(DOCK_SSID,DOCK_PASS);
  ready=Wire.begin(2,1,100000) && units.add(reader,Wire) && units.begin();
}
void sample(){
  Wire.beginTransmission(0x28);
  if(Wire.endTransmission()!=0 || !ready){
    ready=false;stable="FAULT";return;
  }
  units.update();
  std::vector<m5::nfc::a::PICC> tags;
  if(!layer.detect(tags)){
    candidate.clear();
    if(millis()-lastSeen>=1200) stable="NONE";
    return;
  }
  lastSeen=millis();
  std::string uid;
  if(tags.size()==1 && layer.identify(tags.front())) uid=tags.front().uidAsString();
  layer.deactivate();
  stable=(!uid.empty() && candidate==uid)?uid:"CHECK";
  candidate=uid;
}
void loop(){
  sample();
  if(millis()-lastSent>=500){
    lastSent=millis();
    char msg[32]; snprintf(msg,sizeof(msg),"D1 %d %s",bay,stable.c_str());
    Serial.println(msg);
    if(WiFi.status()==WL_CONNECTED && udp.beginPacket(WiFi.broadcastIP(),47832)){
      udp.print(msg);udp.endPacket();
    }
  }
  delay(100);
}
