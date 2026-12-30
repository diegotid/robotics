// Independent C++ canonical-byte oracle. Fixed, PUBLIC SYNTHETIC key only.
// OpenSSL supplies HMAC-SHA256; no cryptographic primitive is implemented here.
#include <openssl/hmac.h>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
using Bytes = std::vector<unsigned char>;
void raw(Bytes& b, const std::string& s) { b.insert(b.end(),s.begin(),s.end()); }
void le(Bytes& b, uint64_t v, unsigned n) { for(unsigned i=0;i<n;++i)b.push_back((v>>(8*i))&255); }
void id(Bytes& b, unsigned v) { b.insert(b.end(),16,v); }
void text(Bytes& b, const std::string& s) { le(b,s.size(),1);raw(b,s); }
void f64(Bytes& b, double value) { uint64_t bits;std::memcpy(&bits,&value,8);le(b,bits,8); }
void domain(Bytes& b,const std::string& value) { raw(b,value);b.push_back(0); }
std::string hex(const Bytes& b) { std::ostringstream s; for(auto v:b)s<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(v);return s.str(); }
Bytes context() { Bytes b;for(unsigned i=1;i<=7;++i)id(b,i);return b; }
Bytes primitive() {
  Bytes b;le(b,0,1);f64(b,double(float(.1)));f64(b,0.);
  f64(b,double(float(.04)));f64(b,0.);le(b,10000,4);le(b,0,4);
  text(b,"synthetic-forward-v1");return b;
}
void append(Bytes& b,const Bytes& a) { b.insert(b.end(),a.begin(),a.end()); }
Bytes clock_packet(bool response) {
  Bytes b;id(b,9);le(b,1000000000,8);le(b,response?1603000000:0,8);le(b,response?1604000000:0,8);return b;
}
Bytes envelope(unsigned kind,const Bytes& payload) {
  Bytes b;domain(b,"QUILLO-E1/AUTH");text(b,"quillo-e1-hmac-sha256-v1");
  le(b,1,2);le(b,kind,2);le(b,1,4);id(b,7);id(b,1);id(b,3);id(b,8);
  le(b,payload.size(),2);append(b,payload);return b;
}
int main() {
  std::map<std::string,Bytes> cases;
  Bytes g;domain(g,"QUILLO-LAB/GRANT/1");append(g,context());append(g,primitive());
  text(g,"synthetic-v1");text(g,"synthetic-caregiver");le(g,1000000000,8);le(g,2000000000,8);id(g,8);id(g,9);cases["grant"]=g;
  Bytes p;domain(p,"QUILLO-LAB/PERMIT/1");append(p,context());le(p,1,8);le(p,1000000000,8);le(p,250,2);id(p,8);id(p,9);text(p,"synthetic-caregiver");cases["permit"]=p;
  cases["clock_request"]=envelope(1,clock_packet(false));cases["clock_reply"]=envelope(2,clock_packet(true));
  Bytes proof;domain(proof,"PAIR/1");id(proof,9);
  cases["pair_pi"]=envelope(1,proof);cases["pair_edge"]=envelope(2,proof);
  cases["profile_grant"]=envelope(3,g);cases["profile_permit"]=envelope(4,p);
  Bytes key;for(unsigned i=0;i<32;++i)key.push_back(i);
  std::cout<<"{";bool first=true;
  for(const auto& item:cases) {
    unsigned n=32;Bytes digest(32);
    if(!HMAC(EVP_sha256(),key.data(),key.size(),item.second.data(),item.second.size(),digest.data(),&n)||n!=32)return 2;
    if(!first) { std::cout<<","; }
    first=false;
    std::cout<<"\""<<item.first<<"\":{\"canonical\":\""<<hex(item.second)<<"\",\"tag\":\""<<hex(digest)<<"\"}";
  }
  std::cout<<"}\n";
}
