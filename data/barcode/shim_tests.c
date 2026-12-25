#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int32_t blood_barcode_encode(const uint8_t *, size_t, int32_t, int64_t, int64_t,
    uint8_t *, size_t, int32_t *, size_t);
int32_t blood_barcode_decode(const uint8_t *, size_t, int64_t, int64_t,
    uint8_t *, size_t, uint8_t *, size_t, int32_t *, size_t);

int main(void)
{
    int32_t dims[2] = {0}, meta[3] = {0};
    uint8_t guard[4] = {11, 22, 33, 44};
    const uint8_t input[] = "hello shim";
    assert(blood_barcode_encode(input, 10, 9, INT64_MAX, INT64_MAX, NULL, 0, dims, 2) == 1);
    assert(blood_barcode_encode(input, 10, 9, INT64_MIN, 1, NULL, 0, dims, 2) == 1);
    assert(blood_barcode_encode(input, 10, 9, 16384, 16384, NULL, 0, dims, 2) == 1);
    assert(blood_barcode_encode(input, 10, 9, 160, 160, NULL, 0, NULL, 2) == 2);
    assert(blood_barcode_encode(input, 10, 9, 160, 160, NULL, 0, dims, 1) == 2);
    assert(blood_barcode_encode(input, 10, 9, 160, 160, NULL, 1, dims, 2) == 2);
    assert(blood_barcode_encode(NULL, 10, 9, 160, 160, NULL, 0, dims, 2) == 3);
    assert(blood_barcode_encode(input, SIZE_MAX, 9, 160, 160, NULL, 0, dims, 2) == 3);
    assert(blood_barcode_encode(input, 10, -1, 160, 160, NULL, 0, dims, 2) == 4);
    assert(blood_barcode_encode(input, 10, 12, 160, 160, NULL, 0, dims, 2) == 4);
    assert(blood_barcode_encode(input, 10, 0, 160, 160, NULL, 0, dims, 2) == 4);
    assert(blood_barcode_encode(input, 10, 10, 160, 160, NULL, 0, dims, 2) == 4);
    assert(blood_barcode_encode(input, 10, 9, 160, 160, guard, 1, dims, 2) == 2);
    assert(guard[0] == 11 && guard[1] == 22 && guard[2] == 33 && guard[3] == 44);
    assert(blood_barcode_decode(NULL, 1024, 32, 32, NULL, 0, NULL, 0, meta, 3) == 2);
    assert(blood_barcode_decode(guard, SIZE_MAX, 32, 32, NULL, 0, NULL, 0, meta, 3) == 2);
    assert(blood_barcode_decode(guard, 1, INT64_MAX, 2, NULL, 0, NULL, 0, meta, 3) == 1);
    assert(blood_barcode_decode(guard, 4, 2, 2, NULL, 0, NULL, 0, NULL, 3) == 2);
    assert(blood_barcode_decode(guard, 4, 2, 2, NULL, 0, NULL, 0, meta, 2) == 2);
    assert(blood_barcode_decode(guard, 4, 2, 2, NULL, 1, NULL, 0, meta, 3) == 2);
    assert(blood_barcode_decode(guard, 4, 2, 2, NULL, 0, NULL, 1, meta, 3) == 2);
    assert(blood_barcode_encode(input, 10, 9, 160, 160, NULL, 0, dims, 2) == 0);
    size_t count = (size_t)dims[0] * dims[1];
    uint8_t *pixels = malloc(count);
    assert(pixels);
    assert(blood_barcode_encode(input, 10, 9, 160, 160, pixels, count, dims, 2) == 0);
    assert(blood_barcode_decode(pixels, count, dims[0], dims[1], NULL, 0, NULL, 0, meta, 3) == 0);
    assert(meta[0] == 9 && meta[1] == 10 && meta[2] == 10);
    assert(blood_barcode_decode(pixels, count, dims[0], dims[1], guard, 1, guard + 2, 1, meta, 3) == 2);
    assert(guard[0] == 11 && guard[1] == 22 && guard[2] == 33 && guard[3] == 44);
    uint8_t text[10], bytes[10];
    assert(blood_barcode_decode(pixels, count, dims[0], dims[1], text, 10, bytes, 10, meta, 3) == 0);
    assert(memcmp(text, input, 10) == 0 && memcmp(bytes, input, 10) == 0);
    const uint8_t nul_input[3] = {'a', 0, 'b'};
    assert(blood_barcode_encode(nul_input, 3, 9, 160, 160, pixels, count, dims, 2) == 0);
    assert(blood_barcode_decode(pixels, count, dims[0], dims[1], NULL, 0, NULL, 0, meta, 3) == 7);
    assert(blood_barcode_decode(pixels, count, dims[0], dims[1], guard, 1, guard + 2, 1, meta, 3) == 7);
    assert(guard[0] == 11 && guard[1] == 22 && guard[2] == 33 && guard[3] == 44);
    free(pixels);
    puts("barcode shim: all boundary and roundtrip checks passed");
    return 0;
}
