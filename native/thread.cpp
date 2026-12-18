// Return nanoseconds of CPU time used by the calling thread on Linux.
#include <node_api.h>
#include <time.h>

namespace {
napi_value read_clock(napi_env env, napi_callback_info) {
    timespec value{};
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &value) != 0) {
        napi_throw_error(env, nullptr, "Cannot read the thread CPU clock");
        return nullptr;
    }
    napi_value result;
    const double ticks = value.tv_sec * 1e9 + value.tv_nsec;
    if (napi_create_double(env, ticks, &result) != napi_ok) {
        return nullptr;
    }
    return result;
}

napi_value init(napi_env env, napi_value exports) {
    napi_property_descriptor property = {
        "nanoseconds", nullptr, read_clock, nullptr, nullptr, nullptr, napi_default, nullptr
    };
    if (napi_define_properties(env, exports, 1, &property) != napi_ok) {
        napi_throw_error(env, nullptr, "Cannot install the thread clock");
        return nullptr;
    }
    return exports;
}
}  // namespace

NAPI_MODULE(fieldbench_thread, init)
