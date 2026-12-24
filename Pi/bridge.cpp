#include "../dock.h"
static dock::Dock board(3);
extern "C" {
void start(int n){board=dock::Dock(n);}
int ingest(const char *s,int len,uint32_t now){
  return board.accept(std::string(s,len),now);
}
const char *status_at(int i,uint32_t now){
  static std::string result;
  result=i>=0 && i<board.n?board.row(i,now):"INVALID";
  return result.c_str();
}
}
