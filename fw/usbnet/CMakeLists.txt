# SPDX-License-Identifier: Apache-2.0
# USB network link test: a Pico shows itself to a phone or a computer as a USB Ethernet adapter (CDC-NCM) and serves a page.
#   cmake -S . -B build -G Ninja -DPICO_SDK_PATH=/path/to/pico-sdk -DPICO_BOARD=pico2_w && ninja -C build    -> build/usbnet.uf2
cmake_minimum_required(VERSION 3.14)

set(PICO_BOARD pico2_w CACHE STRING "Board: pico2_w, pico2, pico_w or pico. No radio is switched on in any of them.")
if(NOT PICO_SDK_PATH)
    set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_SDK_PATH)
    message(FATAL_ERROR "Set PICO_SDK_PATH to a Pico SDK checkout")
endif()
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(usbnet C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

# The page the device serves: src/page.html as the bytes of a C array
file(READ ${CMAKE_CURRENT_LIST_DIR}/src/page.html PAGE_HEX HEX)
string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," PAGE_C "${PAGE_HEX}")
file(WRITE ${CMAKE_CURRENT_BINARY_DIR}/page.inc "${PAGE_C}")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${CMAKE_CURRENT_LIST_DIR}/src/page.html)

set(OWN src/main.c src/usb_descriptors.c src/dhcpd.c src/web.c)
add_executable(usbnet ${OWN})
set_source_files_properties(${OWN} PROPERTIES COMPILE_OPTIONS "-Wall;-Wextra;-Wno-unused-parameter")
target_include_directories(usbnet PRIVATE src ${CMAKE_CURRENT_BINARY_DIR})
target_link_libraries(usbnet PRIVATE
    pico_stdlib pico_unique_id pico_bootrom hardware_adc hardware_watchdog
    tinyusb_device pico_async_context_poll pico_lwip_nosys pico_lwip_mdns)
if(PICO_CYW43_SUPPORTED)
    # Only for the LED, which hangs on the radio chip of the W boards. The radio itself stays off.
    target_link_libraries(usbnet PRIVATE pico_cyw43_arch_none)
endif()
pico_enable_stdio_usb(usbnet 0)      # the USB port is the network adapter
pico_enable_stdio_uart(usbnet 1)
pico_add_extra_outputs(usbnet)
