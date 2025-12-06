// impl.c
#include "impl.h"
#include <ctype.h>
#include <stddef.h>

double compute_average(const int *values, size_t length)
{
    if (values == NULL || length == 0) {
        return 0.0;
    }
    long long sum = 0;
    for (size_t i = 0; i < length; ++i) {
        sum += values[i];
    }
    return (double)sum / (double)length;
}

void to_upper_inplace(char *s)
{
    if (s == NULL) {
        return;
    }
    for (; *s != '\0'; ++s) {
        *s = (char)toupper((unsigned char)*s);
    }
}