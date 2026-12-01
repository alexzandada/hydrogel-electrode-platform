#!/bin/zsh
set -e
MAC_ROOT="${0:A:h:h}"
cd -- "$MAC_ROOT"
cli="${ARDUINO_CLI:-arduino-cli}"
command -v "$cli" >/dev/null 2>&1 || { print -u2 '请安装 arduino-cli，或设置 ARDUINO_CLI 为完整路径。'; exit 1; }
config="${PNN_ARDUINO_CONFIG:-$MAC_ROOT/.toolchain/arduino-cli.yaml}"
fqbn='Seeeduino:samd:seeed_XIAO_m0_plus:usbstack=arduino,debug=off,sercom4=include,txrxled=off'
case "${1:-}" in
  setup)
    mkdir -p .toolchain/{data,downloads,sketchbook}
    if [[ -z "${PNN_ARDUINO_CONFIG:-}" ]]; then
      "$cli" config init --dest-file "$config" --overwrite
      "$cli" config set directories.data "$MAC_ROOT/.toolchain/data" --config-file "$config"
      "$cli" config set directories.downloads "$MAC_ROOT/.toolchain/downloads" --config-file "$config"
      "$cli" config set directories.user "$MAC_ROOT/.toolchain/sketchbook" --config-file "$config"
      "$cli" config set board_manager.additional_urls \
        https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json --config-file "$config"
    fi
    "$cli" core update-index --config-file "$config"
    "$cli" core install Seeeduino:samd@1.8.6 --config-file "$config"
    "$cli" lib install 'Adafruit NeoPixel@1.15.5' --config-file "$config"
    ;;
  build)
    "$cli" compile --config-file "$config" --fqbn "$fqbn" \
      --build-property 'compiler.cpp.extra_flags=-DPNN_ADC_OSR=2048 -O2' \
      --build-path "$MAC_ROOT/build/firmware" firmware/pnn_experiments
    shasum -a 256 build/firmware/pnn_experiments.ino.bin
    ;;
  upload)
    [[ -n "${2:-}" ]] || { print -u2 '用法：firmware.command upload /dev/cu.usbmodemXXXX'; exit 1; }
    # Upload the reviewed image, never a stale local build. Compile output is
    # deliberately separate; replacing the published image is an explicit edit.
    (cd firmware/prebuilt && shasum -a 256 -c SHA256SUMS)
    "$cli" upload --config-file "$config" --fqbn "$fqbn" --port "$2" \
      --input-file "$MAC_ROOT/firmware/prebuilt/epx1.bin" --verify --verbose
    ;;
  *) print -u2 '用法：firmware.command setup | build | upload /dev/cu.usbmodemXXXX'; exit 1 ;;
esac
