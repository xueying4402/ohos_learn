// ffi.c
#include "impl.h"

#ifdef __cplusplus
extern "C" {
#endif

double ffi_compute_average(const int *values, size_t length)
{
    // 调用 impl.c 里实现的业务函数
    return compute_average(values, length);
}

void ffi_to_upper_inplace(char *s)
{
    to_upper_inplace(s);
}

#ifdef __cplusplus
}
#endif