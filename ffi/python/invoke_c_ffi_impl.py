# python.py
from ctypes import (
    CDLL,
    c_int,
    c_double,
    c_size_t,
    c_char_p,
    POINTER,
    create_string_buffer,
)
from typing import List  # ✅ 兼容老版本的类型注解
import os

# 1. 加载刚才编译的动态库
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_PATH = os.path.join(BASE_DIR, "..", "out", "libffi_demo.so")

lib = CDLL(LIB_PATH)

# 2. 声明 C 函数签名（告诉 ctypes 怎么“翻译”参数和返回值）

# double ffi_compute_average(const int *values, size_t length);
lib.ffi_compute_average.argtypes = (POINTER(c_int), c_size_t)
lib.ffi_compute_average.restype = c_double

# void ffi_to_upper_inplace(char *s);
lib.ffi_to_upper_inplace.argtypes = (c_char_p,)
lib.ffi_to_upper_inplace.restype = None


# 3. 写几个 Python 包装函数，便于更直观调用

def py_compute_average(values: List[int]) -> float:
    """
    Python 友好的封装：
    - 接 Python List[int]
    - 转 C int 数组 + 长度
    - 调 C FFI 函数
    - 返回 float
    """
    n = len(values)
    array_type = c_int * n
    c_array = array_type(*values)
    result = lib.ffi_compute_average(c_array, c_size_t(n))
    return float(result)


def py_to_upper_inplace(s: str) -> str:
    """
    把 Python str 变成可修改的 C 字符串 buffer，交给 C 处理，然后再转回 Python str。
    """
    # 注意：create_string_buffer 需要 bytes
    buf = create_string_buffer(s.encode("utf-8"))  # 自动加 \0 结尾
    lib.ffi_to_upper_inplace(buf)
    return buf.value.decode("utf-8")


# 4. 试着跑一下
if __name__ == "__main__":
    nums = [1, 2, 3, 4, 5]
    avg = py_compute_average(nums)
    print("Average of", nums, "=", avg)

    text = "Hello, Foreign Function!"
    upper = py_to_upper_inplace(text)
    print("Before:", text)
    print("After :", upper)