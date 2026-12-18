// Measure just the Node thread that runs QuickJS. This addon is never exposed to guest code.
// Report CPU cycles directly. Do not convert cycles to seconds or assume a fixed clock rate.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <node_api.h>

namespace {
napi_value cycles(napi_env env, napi_callback_info) {
    ULONG64 ticks = 0;
    if (!QueryThreadCycleTime(GetCurrentThread(), &ticks)) {
        napi_throw_error(env, nullptr, "Cannot read CPU cycles");
        return nullptr;
    }
    napi_value result;
    napi_create_double(env, static_cast<double>(ticks), &result);
    return result;
}

napi_value pin(napi_env env, napi_callback_info info) {
    size_t count = 1;
    napi_value arg;
    unsigned index = 0;
    if (napi_get_cb_info(env, info, &count, &arg, nullptr, nullptr) != napi_ok || count != 1 ||
        napi_get_value_uint32(env, arg, &index) != napi_ok || index >= 64 ||
        !SetThreadAffinityMask(GetCurrentThread(), DWORD_PTR(1) << index)) {
        napi_throw_error(env, nullptr, "Cannot pin the benchmark thread");
        return nullptr;
    }
    napi_value result;
    napi_create_uint32(env, GetCurrentProcessorNumber(), &result);
    return result;
}

napi_value init(napi_env env, napi_value exports) {
    napi_property_descriptor properties[] = {
        {"cycles", nullptr, cycles, nullptr, nullptr, nullptr, napi_default, nullptr},
        {"pin", nullptr, pin, nullptr, nullptr, nullptr, napi_default, nullptr},
    };
    if (napi_define_properties(env, exports, 2, properties) != napi_ok) {
        napi_throw_error(env, nullptr, "Cannot install the timing callbacks");
        return nullptr;
    }
    return exports;
}
}  // namespace

NAPI_MODULE(flash_cycles, init)
