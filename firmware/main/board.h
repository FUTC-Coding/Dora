// Waveshare ESP32-C6-LCD-1.69 (the non-touch board): pin map, from Waveshare's ESP-IDF demo.
#pragma once
#include "driver/gpio.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_codec_dev.h"

// LCD: ST7789V2, 240x280, SPI
#define LCD_SPI_HOST   SPI2_HOST
#define LCD_PIN_SCLK   GPIO_NUM_1
#define LCD_PIN_MOSI   GPIO_NUM_2
#define LCD_PIN_DC     GPIO_NUM_3
#define LCD_PIN_RST    GPIO_NUM_4
#define LCD_PIN_CS     GPIO_NUM_5
#define LCD_PIN_BL     GPIO_NUM_6
#define LCD_H_RES      240
#define LCD_V_RES      280
#define LCD_Y_GAP      20
#define LCD_PCLK_HZ    (40 * 1000 * 1000)
#define LCD_DRAW_BUF_ROWS 40

// I2C bus: the ES8311 audio codec
#define I2C_PIN_SCL    GPIO_NUM_7
#define I2C_PIN_SDA    GPIO_NUM_8

// I2S to ES8311
#define I2S_PIN_MCLK   GPIO_NUM_19
#define I2S_PIN_BCLK   GPIO_NUM_20
#define I2S_PIN_LRCK   GPIO_NUM_22
#define I2S_PIN_DOUT   GPIO_NUM_23
#define AUDIO_SAMPLE_RATE 16000

// Buttons / power
#define PIN_BOOT_BTN   GPIO_NUM_9
#define PIN_BAT_EN     GPIO_NUM_15   // drive high to stay powered when running from battery

void board_lcd_init(esp_lcd_panel_io_handle_t *io, esp_lcd_panel_handle_t *panel);
void board_backlight_set(uint8_t percent);
// Start the I2C bus and the speaker. The board's microphone is never switched on.
esp_codec_dev_handle_t board_audio_init(void);
