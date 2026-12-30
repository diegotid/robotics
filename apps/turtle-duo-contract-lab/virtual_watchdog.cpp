// Isolated virtual latch only. No devices, network, ARM endpoint or key material.
// Same 145 ms operating target and 150 ms measured acceptance as the Python rig.
#include <cerrno>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static uint64_t clock_ns(clockid_t clock) {
  timespec ts{};
  if (clock_gettime(clock, &ts)) throw std::runtime_error("clock failure");
  return uint64_t(ts.tv_sec)*1000000000ULL+uint64_t(ts.tv_nsec);
}
struct Cell {
  uint64_t* address;
  uint64_t get() const { return __atomic_load_n(address,__ATOMIC_SEQ_CST); }
  void put(uint64_t value) const { __atomic_store_n(address,value,__ATOMIC_SEQ_CST); }
  bool clear() const {
    uint64_t expected=1;
    return __atomic_compare_exchange_n(address,&expected,0,false,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);
  }
};
int main(int argc,char** argv) {
  if (argc!=18 || !std::getenv("QUILLO_ISOLATED_LAB") ||
      std::strcmp(std::getenv("QUILLO_ISOLATED_LAB"),"1")) return 64;
  const int fd=std::stoi(argv[1]);
  struct stat info{};
  if (fstat(fd,&info) || info.st_size!=4096) return 65;
  void* page=mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  if (page==MAP_FAILED) return 66;
  close(fd);
  Cell cells[16]{};
  for (int i=0;i<16;++i) {
    const auto offset=std::stoul(argv[i+2]);
    if (offset>4088 || offset%8) return 67;
    cells[i].address=reinterpret_cast<uint64_t*>(static_cast<char*>(page)+offset);
    if (!__atomic_is_lock_free(8,cells[i].address)) return 68;
  }
  enum { ACTIVE,OFF,HEALTHY,DEADLINE,COMMAND,EFFECTIVE,POSITIVE,LAST_POSITIVE,
         CUTOFF,REASON,TARGET,WAKEUP,GAP,CPU,GAP_AT,STOP };
  auto previous=clock_ns(CLOCK_MONOTONIC),cpu=clock_ns(CLOCK_THREAD_CPUTIME_ID);
  while (!cells[STOP].get()) {
    const auto stamp=clock_ns(CLOCK_MONOTONIC),used=clock_ns(CLOCK_THREAD_CPUTIME_ID);
    if (stamp-previous>cells[GAP].get()) {
      cells[GAP].put(stamp-previous);cells[CPU].put(used-cpu);cells[GAP_AT].put(stamp);
    }
    previous=stamp;cpu=used;
    const auto deadline=cells[DEADLINE].get();
    const bool off=cells[OFF].get(),healthy=cells[HEALTHY].get();
    if (cells[ACTIVE].get() && (off || !healthy || (deadline<=5000000ULL || stamp>=deadline-5000000ULL))) {
      if (cells[ACTIVE].clear()) {
        cells[CUTOFF].put(clock_ns(CLOCK_MONOTONIC));
        cells[REASON].put(off ? 3 : !healthy ? 4 : 7);
        cells[TARGET].put(deadline>=5000000ULL ? deadline-5000000ULL : 0);
        cells[WAKEUP].put(stamp);cells[DEADLINE].put(0);
      }
    }
    const auto bits=(cells[ACTIVE].get() && !cells[OFF].get() && cells[HEALTHY].get())
      ? cells[COMMAND].get() : 0;
    cells[EFFECTIVE].put(bits);
    double value=0;std::memcpy(&value,&bits,sizeof(value));
    if (value>0) { cells[POSITIVE].put(1);cells[LAST_POSITIVE].put(stamp); }
    const auto next=stamp+1000000ULL;
    timespec until{time_t(next/1000000000ULL),long(next%1000000000ULL)};
    int result;
    do { result=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&until,nullptr); }
    while (result==EINTR);
    if (result) return 69;
  }
  cells[EFFECTIVE].put(0);
  munmap(page,4096);
  return 0;
}
