#include <ZXing/ZXingC.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

enum { OK, DIMENSIONS, IMAGE, CONTENTS, UNSUPPORTED, NOT_FOUND, NATIVE, NUL_PAYLOAD };

static int pixel_count(int64_t width, int64_t height, size_t *count)
{
    if (width <= 0 || height <= 0 || width > 16384 || height > 16384)
        return 0;
    *count = (size_t)width * (size_t)height;
    return *count <= 16777216;
}

static const ZXing_BarcodeFormat formats[] = {
    ZXing_BarcodeFormat_Aztec, ZXing_BarcodeFormat_Codabar,
    ZXing_BarcodeFormat_Code39, ZXing_BarcodeFormat_Code93,
    ZXing_BarcodeFormat_Code128, ZXing_BarcodeFormat_DataMatrix,
    ZXing_BarcodeFormat_EAN8, ZXing_BarcodeFormat_EAN13,
    ZXing_BarcodeFormat_ITF, ZXing_BarcodeFormat_QRCode,
    ZXing_BarcodeFormat_DataBar, ZXing_BarcodeFormat_UPCA,
};

static int format_id(ZXing_BarcodeFormat format)
{
    ZXing_BarcodeFormat sym = ZXing_BarcodeFormatSymbology(format);
    for (int i = 0; i < 12; ++i)
        if (format == formats[i] || (sym == formats[i] && i != 10))
            return i;
    if (format == ZXing_BarcodeFormat_DataBarOmni ||
        format == ZXing_BarcodeFormat_DataBarStk ||
        format == ZXing_BarcodeFormat_DataBarStkOmni)
        return 10;
    return -1;
}

/* No native allocation survives a call, including the sizing pass. */
int32_t blood_barcode_encode(const uint8_t *input, size_t input_len, int32_t format,
    int64_t width, int64_t height, uint8_t *pixels, size_t pixels_len,
    int32_t *dimensions, size_t dimensions_len)
{
    size_t count;
    int status = NATIVE;
    ZXing_CreatorOptions *creator = NULL;
    ZXing_WriterOptions *writer = NULL;
    ZXing_Barcode *barcode = NULL;
    ZXing_Image *image = NULL;
    if (!pixel_count(width, height, &count))
        return DIMENSIONS;
    if (!dimensions || dimensions_len != 2 || (!pixels && pixels_len))
        return IMAGE;
    if (format < 0 || format >= 12 || format == 0 || format == 10)
        return UNSUPPORTED;
    if (!input || input_len == 0 || input_len > 65536)
        return CONTENTS;
    if (format == 8 && input_len % 2 != 0)
        return CONTENTS;
    if ((format == 6 && input_len != 7 && input_len != 8) ||
        (format == 7 && input_len != 12 && input_len != 13) ||
        (format == 11 && input_len != 11 && input_len != 12))
        return CONTENTS;
    creator = ZXing_CreatorOptions_new(formats[format]);
    if (!creator)
        goto done;
    barcode = ZXing_CreateBarcodeFromText((const char *)input, (int)input_len, creator);
    if (!barcode || !ZXing_Barcode_isValid(barcode)) {
        status = CONTENTS;
        goto done;
    }
    writer = ZXing_WriterOptions_new();
    if (!writer)
        goto done;
    ZXing_WriterOptions_setScale(writer, 1);
    ZXing_WriterOptions_setAddHRT(writer, false);
    ZXing_WriterOptions_setAddQuietZones(writer, true);
    image = ZXing_WriteBarcodeToImage(barcode, writer);
    if (!image || ZXing_Image_format(image) != ZXing_ImageFormat_Lum)
        goto done;
    int sw = ZXing_Image_width(image), sh = ZXing_Image_height(image);
    const uint8_t *source = ZXing_Image_data(image);
    if (!source || !pixel_count(sw, sh, &count))
        goto done;
    int w = width > sw ? (int)width : sw;
    int h = height > sh ? (int)height : sh;
    if (!pixel_count(w, h, &count)) {
        status = DIMENSIONS;
        goto done;
    }
    dimensions[0] = w;
    dimensions[1] = h;
    if (pixels_len == 0) {
        status = OK;
        goto done;
    }
    if (pixels_len != count) {
        status = IMAGE;
        goto done;
    }
    int scale = w / sw;
    int matrix = format == 5 || format == 9;
    if (matrix && h / sh < scale)
        scale = h / sh;
    int rw = sw * scale, rh = matrix ? sh * scale : h;
    int left = (w - rw) / 2, top = (h - rh) / 2;
    memset(pixels, 255, pixels_len);
    for (int y = 0; y < rh; ++y) {
        int sy = matrix ? y / scale : (int)((int64_t)y * sh / rh);
        for (int x = 0; x < rw; ++x)
            pixels[(size_t)(top + y) * w + left + x] = source[(size_t)sy * sw + x / scale];
    }
    status = OK;
done:
    if (image) ZXing_Image_delete(image);
    if (writer) ZXing_WriterOptions_delete(writer);
    if (barcode) ZXing_Barcode_delete(barcode);
    if (creator) ZXing_CreatorOptions_delete(creator);
    return status;
}

int32_t blood_barcode_decode(const uint8_t *pixels, size_t pixels_len,
    int64_t width, int64_t height, uint8_t *text, size_t text_len,
    uint8_t *bytes, size_t bytes_len, int32_t *metadata, size_t metadata_len)
{
    size_t count;
    int status = NATIVE;
    ZXing_ImageView *image = NULL;
    ZXing_ReaderOptions *options = NULL;
    ZXing_Barcodes *barcodes = NULL;
    char *native_text = NULL;
    uint8_t *native_bytes = NULL;
    if (!pixel_count(width, height, &count))
        return DIMENSIONS;
    if (!pixels || pixels_len != count || !metadata || metadata_len != 3 ||
        (!text && text_len) || (!bytes && bytes_len))
        return IMAGE;
    image = ZXing_ImageView_new_checked(pixels, (int)pixels_len,
        (int)width, (int)height, ZXing_ImageFormat_Lum, (int)width, 1);
    options = ZXing_ReaderOptions_new();
    if (!image || !options)
        goto done;
    ZXing_ReaderOptions_setFormats(options, formats, 12);
    ZXing_ReaderOptions_setTryHarder(options, true);
    ZXing_ReaderOptions_setTextMode(options, ZXing_TextMode_Plain);
    for (int pure = 0; pure <= 1; ++pure) {
        ZXing_ReaderOptions_setIsPure(options, pure != 0);
        barcodes = ZXing_ReadBarcodes(image, options);
        if (!barcodes)
            goto done;
        for (int i = 0; i < ZXing_Barcodes_size(barcodes); ++i) {
            const ZXing_Barcode *barcode = ZXing_Barcodes_at(barcodes, i);
            if (!barcode || !ZXing_Barcode_isValid(barcode))
                continue;
            int format = format_id(ZXing_Barcode_format(barcode));
            if (format < 0)
                continue;
            int raw_len = 0;
            native_bytes = ZXing_Barcode_bytes(barcode, &raw_len);
            if (raw_len < 0 || raw_len > 65536 || (!native_bytes && raw_len))
                goto done;
            /* The C text getter has no length, so reject NUL rather than truncate it. */
            if (raw_len && memchr(native_bytes, 0, (size_t)raw_len)) {
                status = NUL_PAYLOAD;
                goto done;
            }
            native_text = ZXing_Barcode_text(barcode);
            if (!native_text)
                goto done;
            size_t len = strlen(native_text);
            if (len > 262144)
                goto done;
            /* The Go reader tries UPC-A before EAN-13. */
            int skip = format == 7 && len == 13 && raw_len == 13 &&
                native_text[0] == '0' && native_bytes[0] == '0';
            if (skip) {
                format = 11;
            }
            /* RSS-14's Go reader returns the GTIN without the GS1 application identifier. */
            if (format == 10 && len == 16 && raw_len == 16 &&
                memcmp(native_text, "01", 2) == 0 && memcmp(native_bytes, "01", 2) == 0)
                skip = 2;
            len -= (size_t)skip;
            raw_len -= skip;
            metadata[0] = format;
            metadata[1] = (int32_t)len;
            metadata[2] = raw_len;
            if (text_len != 0 || bytes_len != 0) {
                if (text_len != len || bytes_len != (size_t)raw_len) {
                    status = IMAGE;
                    goto done;
                }
                if (len) memcpy(text, native_text + skip, len);
                if (raw_len) memcpy(bytes, native_bytes + skip, (size_t)raw_len);
            }
            status = OK;
            goto done;
        }
        ZXing_Barcodes_delete(barcodes);
        barcodes = NULL;
    }
    status = NOT_FOUND;
done:
    ZXing_free(native_text);
    ZXing_free(native_bytes);
    if (barcodes) ZXing_Barcodes_delete(barcodes);
    if (options) ZXing_ReaderOptions_delete(options);
    if (image) ZXing_ImageView_delete(image);
    return status;
}
