#include <M5EPD.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include "../../dock.h"
#if __has_include("dock_wifi.h")
#include "dock_wifi.h"
#else
#define DOCK_SSID ""
#define DOCK_PASS ""
#endif
constexpr int countBays=3;
dock::Dock board(countBays);
WiFiUDP udp;
M5EPD_Canvas screen(&M5.EPD);
std::string previous;
bool listening=false;
void setup(){
  M5.begin(false,false,true,false,false);
  M5.EPD.SetRotation(90); M5.EPD.Clear(true);
  if(!screen.createCanvas(540,960)){Serial.println("Canvas failed");while(true)delay(1000);}
  WiFi.mode(WIFI_STA);
  if(strlen(DOCK_SSID)) WiFi.begin(DOCK_SSID,DOCK_PASS);
}
void loop(){
  if(WiFi.status()!=WL_CONNECTED){
    if(listening) udp.stop();
    listening=false;
  }else if(!listening) listening=udp.begin(47832);
  for(int k=0;listening && k<20;k++){
    int len=udp.parsePacket(); if(!len) break;
    char buf[32]; int got=udp.read(buf,sizeof(buf));
    if(got==len && len<=25) board.accept(std::string(buf,len),millis());
    udp.flush();
  }
  uint32_t now=millis();
  std::string title=listening?WiFi.localIP().toString().c_str():"NO WI-FI";
  std::string key=title,rows[5];
  for(int i=0;i<countBays;i++){rows[i]=board.row(i,now);key+="|"+rows[i];}
  static uint32_t painted=0;
  if(key!=previous && (previous.empty() || now-painted>=1800)){
    screen.fillCanvas(0);screen.setTextColor(15);screen.setTextSize(4);
    screen.drawString("CLIPBOARD DOCK",20,24);
    screen.setTextSize(2);screen.drawString(title.c_str(),20,85);
    int h=780/countBays;
    for(int i=0;i<countBays;i++){
      int y=130+i*h; auto &s=rows[i];
      bool alert=s.find("HOLD")==0 || s.find("CHECK")==0 || s=="READER FAULT";
      screen.fillRect(0,y,540,3,15);
      if(alert) screen.fillRect(0,y,540,h-5,15);
      screen.setTextColor(alert?0:15);screen.setTextSize(3);
      screen.drawString(String("BAY 0")+String(i+1),20,y+18);
      screen.setTextSize(5);screen.drawString(s.c_str(),20,y+h/2-8);
    }
    screen.setTextColor(15);screen.setTextSize(2);screen.drawString("OpenFACT   /   BENCH ONLY",20,920);
    screen.pushCanvas(0,0,UPDATE_MODE_GC16);previous=key;painted=now;
    Serial.println(key.c_str());
  }
  delay(25);
}
