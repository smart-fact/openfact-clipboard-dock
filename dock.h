#pragma once
#include <string>
#include <stdint.h>
#include <cstring>
namespace dock {
struct Job {const char *tag,*number; bool hold;};
static const Job jobs[]={
  {"01020304","14282",false},{"01020305","14283",true},
  {"01020306","14284",false},{"01020307","14285",false},{"01020308","14286",false}
};
struct Bay {std::string value; uint32_t at=0;};
struct Dock {
  Bay bays[5];
  int n;
  explicit Dock(int count):n(count==5?5:3){}
  bool accept(const std::string &s,uint32_t now){
    if(s.size()<6 || s.compare(0,3,"D1 ") || s[3]<'1' || s[3]>='1'+n || s[4]!=' ') return false;
    auto v=s.substr(5);
    if(v!="NONE" && v!="FAULT" && v!="CHECK" &&
       ((v.size()!=8 && v.size()!=14 && v.size()!=20) ||
        v.find_first_not_of("0123456789ABCDEF")!=std::string::npos)) return false;
    Bay &b=bays[s[3]-'1']; b.value=v; b.at=now; return true;
  }
  std::string row(int i,uint32_t now){
    auto &b=bays[i]; auto &v=b.value;
    if(v.empty() || uint32_t(now-b.at)>=5000){v.clear();return "OFFLINE";}
    if(v=="NONE") return "NO TAG";
    if(v=="FAULT") return "READER FAULT";
    if(v=="CHECK") return "CHECK TAG";
    for(int j=0;j<n;j++)
      if(j!=i && bays[j].value==v && uint32_t(now-bays[j].at)<5000) return "CHECK BOTH";
    for(auto &job:jobs) if(v==job.tag) return std::string(job.hold?"HOLD ":"JOB ")+job.number;
    return "UNPAIRED";
  }
};
}
