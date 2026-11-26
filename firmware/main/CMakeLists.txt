# The voice clips (clips.c and clips/*.pcm) are embedded as binary data: yours, if tools/make_clips.py made
# them, else the default voice in default/.
if(EXISTS "${CMAKE_CURRENT_LIST_DIR}/clips.c")
    set(CLIP_DIR "${CMAKE_CURRENT_LIST_DIR}")
else()
    set(CLIP_DIR "${CMAKE_CURRENT_LIST_DIR}/default")
endif()
file(GLOB CLIP_FILES "${CLIP_DIR}/clips/*.pcm")

idf_component_register(SRCS "main.c" "board.c" "face.c" "audio.c" "${CLIP_DIR}/clips.c" "net.c"
                       INCLUDE_DIRS "."
                       EMBED_FILES ${CLIP_FILES}
                       REQUIRES esp_lcd esp_driver_spi esp_driver_gpio esp_driver_ledc
                                esp_driver_i2c esp_driver_i2s esp_timer
                                esp_wifi esp_netif esp_event nvs_flash esp_http_client json mbedtls)

# make_clips.py writes clips.c anew each time (and touches this file): look for added and removed clips then
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${CLIP_DIR}/clips.c")
