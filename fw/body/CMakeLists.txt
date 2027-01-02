# SPDX-License-Identifier: Apache-2.0
# The body board's firmware on a Raspberry Pi Pico 2, until there is a main board:
#   cmake -S . -B build -G Ninja -DPICO_SDK_PATH=/path/to/pico-sdk && ninja -C build      -> build/pocketbody-full.uf2
cmake_minimum_required(VERSION 3.14)

set(PICO_BOARD pico2 CACHE STRING "Board type: one without a radio, so that none disturbs the electrodes")
if(NOT PICO_SDK_PATH)
    set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_SDK_PATH)
    message(FATAL_ERROR "Set PICO_SDK_PATH to a Pico SDK checkout")
endif()
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(pocketbody C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

# craftcore at a pinned commit; -DCRAFTCORE_PATH=/path/to/craftcore uses a local checkout
set(CRAFTCORE_COMMIT "34abff1c01e397f7da762c2afba464e816d98bfb" CACHE STRING "craftcore commit to build against")
if(NOT CRAFTCORE_PATH)
    include(FetchContent)
    FetchContent_Declare(craftcore GIT_REPOSITORY https://github.com/hardcraft-ai/craftcore.git GIT_TAG ${CRAFTCORE_COMMIT})
    FetchContent_MakeAvailable(craftcore)
    set(CRAFTCORE_PATH ${craftcore_SOURCE_DIR})
endif()
include(${CRAFTCORE_PATH}/fw-pico/craftcore.cmake)

add_executable(pocketbody src/main.c src/ecg.c src/light.c)
target_compile_definitions(pocketbody PRIVATE USBD_MANUFACTURER="Hardcraft" USBD_PRODUCT="PocketCraft body board")
target_compile_options(pocketbody PRIVATE -Wall -Wextra -Wno-unused-parameter)
craft_firmware(pocketbody VERSION 0.1.0)
