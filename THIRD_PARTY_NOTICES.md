# Third-party notices

The generated application/model code uses the root MIT license; the firmware package also declares MIT OR Apache-2.0. Original dataset and fixture content uses CC0-1.0. Dependencies keep their own license terms. This inventory covers locked registry dependencies across the desktop, trainer, and firmware. Some target-specific or optional packages are not linked into a particular binary.

Upstream license/notice files available in the installed source packages are preserved in `third_party_licenses/`. Source and additional package information are available at `https://crates.io/crates/NAME/VERSION` for each entry. The ESP32 merged image includes the upstream Espressif bootloader distributed by espflash; its provenance is documented in the firmware manifest. The separately downloaded Qwen/llama.cpp test backend is not redistributed here.

| Package | Version | Declared license | Included notice files |
|---|---|---|---|
| adler2 | 2.0.1 | 0BSD OR MIT OR Apache-2.0 | third_party_licenses/adler2-2.0.1/LICENSE-MIT; third_party_licenses/adler2-2.0.1/LICENSE-APACHE; third_party_licenses/adler2-2.0.1/LICENSE-0BSD |
| aligned | 0.4.3 | MIT OR Apache-2.0 | third_party_licenses/aligned-0.4.3/LICENSE-MIT; third_party_licenses/aligned-0.4.3/LICENSE-APACHE |
| as-slice | 0.2.1 | MIT OR Apache-2.0 | third_party_licenses/as-slice-0.2.1/LICENSE-MIT; third_party_licenses/as-slice-0.2.1/LICENSE-APACHE |
| ascii | 1.1.0 | Apache-2.0 OR MIT | third_party_licenses/ascii-1.1.0/LICENSE-MIT; third_party_licenses/ascii-1.1.0/LICENSE-APACHE |
| autocfg | 1.5.1 | Apache-2.0 OR MIT | third_party_licenses/autocfg-1.5.1/LICENSE-MIT; third_party_licenses/autocfg-1.5.1/LICENSE-APACHE |
| base64 | 0.22.1 | MIT OR Apache-2.0 | third_party_licenses/base64-0.22.1/LICENSE-MIT; third_party_licenses/base64-0.22.1/LICENSE-APACHE |
| bitfield | 0.19.5 | MIT OR Apache-2.0 | third_party_licenses/bitfield-0.19.5/LICENSE-MIT; third_party_licenses/bitfield-0.19.5/LICENSE-APACHE |
| bitfield-macros | 0.19.5 | MIT OR Apache-2.0 | third_party_licenses/bitfield-macros-0.19.5/LICENSE-MIT; third_party_licenses/bitfield-macros-0.19.5/LICENSE-APACHE |
| bitflags | 2.13.2 | See crates.io package; source not needed in this build | not copied (not installed) |
| block-buffer | 0.10.4 | MIT OR Apache-2.0 | third_party_licenses/block-buffer-0.10.4/LICENSE-MIT; third_party_licenses/block-buffer-0.10.4/LICENSE-APACHE |
| block-buffer | 0.12.2 | MIT OR Apache-2.0 | third_party_licenses/block-buffer-0.12.2/LICENSE-MIT; third_party_licenses/block-buffer-0.12.2/LICENSE-APACHE |
| block-device-driver | 0.2.0 | MIT | third_party_licenses/block-device-driver-0.2.0/LICENSE-MIT; third_party_licenses/block-device-driver-0.2.0/LICENSE-APACHE |
| bytemuck | 1.25.2 | Zlib OR Apache-2.0 OR MIT | third_party_licenses/bytemuck-1.25.2/LICENSE-ZLIB; third_party_licenses/bytemuck-1.25.2/LICENSE-MIT; third_party_licenses/bytemuck-1.25.2/LICENSE-APACHE |
| byteorder | 1.5.1 | Unlicense OR MIT | third_party_licenses/byteorder-1.5.1/LICENSE-MIT; third_party_licenses/byteorder-1.5.1/COPYING |
| cc | 1.14.0 | MIT OR Apache-2.0 | third_party_licenses/cc-1.14.0/LICENSE-MIT; third_party_licenses/cc-1.14.0/LICENSE-APACHE |
| cfg-if | 1.0.5 | MIT OR Apache-2.0 | third_party_licenses/cfg-if-1.0.5/LICENSE-MIT; third_party_licenses/cfg-if-1.0.5/LICENSE-APACHE |
| chunked_transfer | 1.5.0 | MIT OR Apache-2.0 | third_party_licenses/chunked_transfer-1.5.0/LICENSE-MIT; third_party_licenses/chunked_transfer-1.5.0/LICENSE-APACHE |
| core-foundation | 0.9.4 | See crates.io package; source not needed in this build | not copied (not installed) |
| core-foundation-sys | 0.8.7 | See crates.io package; source not needed in this build | not copied (not installed) |
| cpufeatures | 0.2.17 | MIT OR Apache-2.0 | third_party_licenses/cpufeatures-0.2.17/LICENSE-MIT; third_party_licenses/cpufeatures-0.2.17/LICENSE-APACHE |
| cpufeatures | 0.3.2 | MIT OR Apache-2.0 | third_party_licenses/cpufeatures-0.3.2/LICENSE-MIT; third_party_licenses/cpufeatures-0.3.2/LICENSE-APACHE |
| crc32fast | 1.5.6 | MIT OR Apache-2.0 | third_party_licenses/crc32fast-1.5.6/LICENSE-MIT; third_party_licenses/crc32fast-1.5.6/LICENSE-APACHE |
| critical-section | 1.2.0 | MIT OR Apache-2.0 | third_party_licenses/critical-section-1.2.0/LICENSE-MIT; third_party_licenses/critical-section-1.2.0/LICENSE-APACHE |
| crypto-common | 0.1.7 | MIT OR Apache-2.0 | third_party_licenses/crypto-common-0.1.7/LICENSE-MIT; third_party_licenses/crypto-common-0.1.7/LICENSE-APACHE |
| crypto-common | 0.2.2 | MIT OR Apache-2.0 | third_party_licenses/crypto-common-0.2.2/LICENSE-MIT; third_party_licenses/crypto-common-0.2.2/LICENSE-APACHE |
| darling | 0.21.3 | MIT | third_party_licenses/darling-0.21.3/LICENSE |
| darling | 0.24.1 | MIT | third_party_licenses/darling-0.24.1/LICENSE |
| darling_core | 0.21.3 | MIT | third_party_licenses/darling_core-0.21.3/LICENSE |
| darling_core | 0.24.1 | MIT | third_party_licenses/darling_core-0.24.1/LICENSE |
| darling_macro | 0.21.3 | MIT | third_party_licenses/darling_macro-0.21.3/LICENSE |
| darling_macro | 0.24.1 | MIT | third_party_licenses/darling_macro-0.24.1/LICENSE |
| delegate | 0.13.5 | MIT OR Apache-2.0 | See upstream package |
| digest | 0.10.7 | MIT OR Apache-2.0 | third_party_licenses/digest-0.10.7/LICENSE-MIT; third_party_licenses/digest-0.10.7/LICENSE-APACHE |
| digest | 0.11.3 | MIT OR Apache-2.0 | third_party_licenses/digest-0.11.3/LICENSE-MIT; third_party_licenses/digest-0.11.3/LICENSE-APACHE |
| displaydoc | 0.2.7 | MIT OR Apache-2.0 | third_party_licenses/displaydoc-0.2.7/LICENSE-MIT; third_party_licenses/displaydoc-0.2.7/LICENSE-APACHE |
| document-features | 0.2.12 | MIT OR Apache-2.0 | third_party_licenses/document-features-0.2.12/LICENSE-MIT; third_party_licenses/document-features-0.2.12/LICENSE-APACHE |
| embassy-embedded-hal | 0.6.0 | MIT OR Apache-2.0 | See upstream package |
| embassy-futures | 0.1.2 | MIT OR Apache-2.0 | See upstream package |
| embassy-hal-internal | 0.4.0 | MIT OR Apache-2.0 | See upstream package |
| embassy-sync | 0.6.2 | MIT OR Apache-2.0 | See upstream package |
| embassy-sync | 0.7.2 | MIT OR Apache-2.0 | See upstream package |
| embassy-sync | 0.8.0 | MIT OR Apache-2.0 | See upstream package |
| embassy-time | 0.5.2 | MIT OR Apache-2.0 | See upstream package |
| embassy-time-driver | 0.2.3 | MIT OR Apache-2.0 | See upstream package |
| embassy-usb-driver | 0.2.2 | MIT OR Apache-2.0 | See upstream package |
| embassy-usb-synopsys-otg | 0.4.0 | MIT OR Apache-2.0 | See upstream package |
| embedded-can | 0.4.1 | MIT OR Apache-2.0 | third_party_licenses/embedded-can-0.4.1/LICENSE-MIT; third_party_licenses/embedded-can-0.4.1/LICENSE-APACHE |
| embedded-hal | 0.2.7 | MIT OR Apache-2.0 | third_party_licenses/embedded-hal-0.2.7/LICENSE-MIT; third_party_licenses/embedded-hal-0.2.7/LICENSE-APACHE |
| embedded-hal | 1.0.0 | MIT OR Apache-2.0 | third_party_licenses/embedded-hal-1.0.0/LICENSE-MIT; third_party_licenses/embedded-hal-1.0.0/LICENSE-APACHE |
| embedded-hal-async | 1.0.0 | MIT OR Apache-2.0 | third_party_licenses/embedded-hal-async-1.0.0/LICENSE-MIT; third_party_licenses/embedded-hal-async-1.0.0/LICENSE-APACHE |
| embedded-io | 0.6.1 | MIT OR Apache-2.0 | third_party_licenses/embedded-io-0.6.1/LICENSE-MIT; third_party_licenses/embedded-io-0.6.1/LICENSE-APACHE |
| embedded-io | 0.7.1 | MIT OR Apache-2.0 | third_party_licenses/embedded-io-0.7.1/LICENSE-MIT; third_party_licenses/embedded-io-0.7.1/LICENSE-APACHE |
| embedded-io-async | 0.6.1 | MIT OR Apache-2.0 | third_party_licenses/embedded-io-async-0.6.1/LICENSE-MIT; third_party_licenses/embedded-io-async-0.6.1/LICENSE-APACHE |
| embedded-io-async | 0.7.0 | MIT OR Apache-2.0 | third_party_licenses/embedded-io-async-0.7.0/LICENSE-MIT; third_party_licenses/embedded-io-async-0.7.0/LICENSE-APACHE |
| embedded-storage | 0.3.2 | MIT OR Apache-2.0 | See upstream package |
| embedded-storage-async | 0.4.2 | MIT OR Apache-2.0 | third_party_licenses/embedded-storage-async-0.4.2/LICENSE-MIT; third_party_licenses/embedded-storage-async-0.4.2/LICENSE-APACHE |
| enumset | 1.1.15 | MIT/Apache-2.0 | third_party_licenses/enumset-1.1.15/LICENSE-MIT; third_party_licenses/enumset-1.1.15/LICENSE-APACHE |
| enumset_derive | 0.15.1 | MIT/Apache-2.0 | third_party_licenses/enumset_derive-0.15.1/LICENSE-MIT; third_party_licenses/enumset_derive-0.15.1/LICENSE-APACHE |
| equivalent | 1.0.3 | Apache-2.0 OR MIT | third_party_licenses/equivalent-1.0.3/LICENSE-MIT; third_party_licenses/equivalent-1.0.3/LICENSE-APACHE |
| esp-bootloader-esp-idf | 0.6.0 | MIT OR Apache-2.0 | See upstream package |
| esp-config | 0.8.0 | MIT OR Apache-2.0 | See upstream package |
| esp-hal | 1.2.3 | MIT OR Apache-2.0 | See upstream package |
| esp-hal-procmacros | 0.23.0 | MIT OR Apache-2.0 | See upstream package |
| esp-metadata-generated | 0.5.3 | MIT OR Apache-2.0 | See upstream package |
| esp-riscv-rt | 0.15.0 | MIT OR Apache-2.0 | See upstream package |
| esp-rom-sys | 0.1.5 | MIT OR Apache-2.0 | See upstream package |
| esp-storage | 0.10.0 | MIT OR Apache-2.0 | See upstream package |
| esp-sync | 0.3.0 | MIT OR Apache-2.0 | See upstream package |
| esp32 | 0.41.0 | MIT OR Apache-2.0 | See upstream package |
| esp32c2 | 0.30.0 | MIT OR Apache-2.0 | See upstream package |
| esp32c3 | 0.33.0 | MIT OR Apache-2.0 | See upstream package |
| esp32c5 | 0.3.0 | MIT OR Apache-2.0 | See upstream package |
| esp32c6 | 0.24.0 | MIT OR Apache-2.0 | See upstream package |
| esp32c61 | 0.4.0 | MIT OR Apache-2.0 | See upstream package |
| esp32h2 | 0.20.0 | MIT OR Apache-2.0 | See upstream package |
| esp32p4 | 0.3.0 | MIT OR Apache-2.0 | See upstream package |
| esp32s2 | 0.32.0 | MIT OR Apache-2.0 | See upstream package |
| esp32s3 | 0.36.0 | MIT OR Apache-2.0 | See upstream package |
| esp32s31 | 0.3.0 | MIT OR Apache-2.0 | See upstream package |
| find-msvc-tools | 0.1.18 | MIT OR Apache-2.0 | third_party_licenses/find-msvc-tools-0.1.18/LICENSE-MIT; third_party_licenses/find-msvc-tools-0.1.18/LICENSE-APACHE |
| flate2 | 1.1.11 | MIT OR Apache-2.0 | third_party_licenses/flate2-1.1.11/LICENSE-MIT; third_party_licenses/flate2-1.1.11/LICENSE-APACHE |
| fnv | 1.0.7 | Apache-2.0 / MIT | third_party_licenses/fnv-1.0.7/LICENSE-MIT; third_party_licenses/fnv-1.0.7/LICENSE-APACHE |
| form_urlencoded | 1.2.3 | MIT OR Apache-2.0 | third_party_licenses/form_urlencoded-1.2.3/LICENSE-MIT; third_party_licenses/form_urlencoded-1.2.3/LICENSE-APACHE |
| fugit | 0.5.0 | MIT OR Apache-2.0 | third_party_licenses/fugit-0.5.0/LICENSE-MIT; third_party_licenses/fugit-0.5.0/LICENSE-APACHE |
| futures-core | 0.3.34 | MIT OR Apache-2.0 | third_party_licenses/futures-core-0.3.34/LICENSE-MIT; third_party_licenses/futures-core-0.3.34/LICENSE-APACHE |
| futures-sink | 0.3.34 | MIT OR Apache-2.0 | third_party_licenses/futures-sink-0.3.34/LICENSE-MIT; third_party_licenses/futures-sink-0.3.34/LICENSE-APACHE |
| futures-task | 0.3.34 | MIT OR Apache-2.0 | third_party_licenses/futures-task-0.3.34/LICENSE-MIT; third_party_licenses/futures-task-0.3.34/LICENSE-APACHE |
| futures-util | 0.3.34 | MIT OR Apache-2.0 | third_party_licenses/futures-util-0.3.34/LICENSE-MIT; third_party_licenses/futures-util-0.3.34/LICENSE-APACHE |
| gcd | 2.3.0 | MIT/Apache-2.0 | third_party_licenses/gcd-2.3.0/LICENSE-MIT; third_party_licenses/gcd-2.3.0/LICENSE-APACHE |
| generic-array | 0.14.7 | MIT | third_party_licenses/generic-array-0.14.7/LICENSE |
| getrandom | 0.2.17 | MIT OR Apache-2.0 | third_party_licenses/getrandom-0.2.17/LICENSE-MIT; third_party_licenses/getrandom-0.2.17/LICENSE-APACHE |
| hash32 | 0.3.1 | MIT OR Apache-2.0 | third_party_licenses/hash32-0.3.1/LICENSE-MIT; third_party_licenses/hash32-0.3.1/LICENSE-APACHE |
| hashbrown | 0.17.2 | MIT OR Apache-2.0 | third_party_licenses/hashbrown-0.17.2/LICENSE-MIT; third_party_licenses/hashbrown-0.17.2/LICENSE-APACHE |
| heapless | 0.8.0 | MIT OR Apache-2.0 | third_party_licenses/heapless-0.8.0/LICENSE-MIT; third_party_licenses/heapless-0.8.0/LICENSE-APACHE |
| heapless | 0.9.4 | MIT OR Apache-2.0 | third_party_licenses/heapless-0.9.4/LICENSE-MIT; third_party_licenses/heapless-0.9.4/LICENSE-APACHE |
| heck | 0.5.0 | MIT OR Apache-2.0 | third_party_licenses/heck-0.5.0/LICENSE-MIT; third_party_licenses/heck-0.5.0/LICENSE-APACHE |
| httpdate | 1.0.3 | MIT OR Apache-2.0 | third_party_licenses/httpdate-1.0.3/LICENSE-MIT; third_party_licenses/httpdate-1.0.3/LICENSE-APACHE |
| hybrid-array | 0.4.16 | MIT OR Apache-2.0 | third_party_licenses/hybrid-array-0.4.16/LICENSE-MIT; third_party_licenses/hybrid-array-0.4.16/LICENSE-APACHE |
| icu_collections | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_collections-2.4.0/LICENSE |
| icu_locale_core | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_locale_core-2.4.0/LICENSE |
| icu_normalizer | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_normalizer-2.4.0/LICENSE |
| icu_normalizer_data | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_normalizer_data-2.4.0/LICENSE |
| icu_properties | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_properties-2.4.0/LICENSE |
| icu_properties_data | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_properties_data-2.4.0/LICENSE |
| icu_provider | 2.4.0 | Unicode-3.0 | third_party_licenses/icu_provider-2.4.0/LICENSE |
| ident_case | 1.0.1 | MIT/Apache-2.0 | third_party_licenses/ident_case-1.0.1/LICENSE |
| idna | 1.1.0 | MIT OR Apache-2.0 | third_party_licenses/idna-1.1.0/LICENSE-MIT; third_party_licenses/idna-1.1.0/LICENSE-APACHE |
| idna_adapter | 1.2.2 | Apache-2.0 OR MIT | third_party_licenses/idna_adapter-1.2.2/LICENSE-MIT; third_party_licenses/idna_adapter-1.2.2/LICENSE-APACHE |
| indexmap | 2.15.0 | Apache-2.0 OR MIT | third_party_licenses/indexmap-2.15.0/LICENSE-MIT; third_party_licenses/indexmap-2.15.0/LICENSE-APACHE |
| indoc | 2.0.8 | MIT OR Apache-2.0 | third_party_licenses/indoc-2.0.8/LICENSE-MIT; third_party_licenses/indoc-2.0.8/LICENSE-APACHE |
| instability | 0.3.14 | MIT | third_party_licenses/instability-0.3.14/LICENSE.md |
| itoa | 1.0.19 | MIT OR Apache-2.0 | third_party_licenses/itoa-1.0.19/LICENSE-MIT; third_party_licenses/itoa-1.0.19/LICENSE-APACHE |
| jiff | 0.2.46 | Unlicense OR MIT | third_party_licenses/jiff-0.2.46/LICENSE-MIT; third_party_licenses/jiff-0.2.46/COPYING |
| jiff-core | 0.1.8 | Unlicense OR MIT | third_party_licenses/jiff-core-0.1.8/LICENSE-MIT; third_party_licenses/jiff-core-0.1.8/COPYING |
| jiff-static | 0.2.46 | Unlicense OR MIT | third_party_licenses/jiff-static-0.2.46/LICENSE-MIT; third_party_licenses/jiff-static-0.2.46/COPYING |
| libc | 0.2.191 | MIT OR Apache-2.0 | third_party_licenses/libc-0.2.191/LICENSE-MIT; third_party_licenses/libc-0.2.191/LICENSE-APACHE |
| litemap | 0.8.3 | Unicode-3.0 | third_party_licenses/litemap-0.8.3/LICENSE |
| litrs | 1.1.0 | MIT OR Apache-2.0 | third_party_licenses/litrs-1.1.0/LICENSE-MIT; third_party_licenses/litrs-1.1.0/LICENSE-APACHE |
| log | 0.4.35 | MIT OR Apache-2.0 | third_party_licenses/log-0.4.35/LICENSE-MIT; third_party_licenses/log-0.4.35/LICENSE-APACHE |
| memchr | 2.8.4 | Unlicense OR MIT | third_party_licenses/memchr-2.8.4/LICENSE-MIT; third_party_licenses/memchr-2.8.4/COPYING |
| miniz_oxide | 0.9.1 | MIT OR Zlib OR Apache-2.0 | third_party_licenses/miniz_oxide-0.9.1/LICENSE-ZLIB.md; third_party_licenses/miniz_oxide-0.9.1/LICENSE-MIT.md; third_party_licenses/miniz_oxide-0.9.1/LICENSE-APACHE.md; third_party_licenses/miniz_oxide-0.9.1/LICENSE |
| nb | 0.1.3 | MIT OR Apache-2.0 | third_party_licenses/nb-0.1.3/LICENSE-MIT; third_party_licenses/nb-0.1.3/LICENSE-APACHE |
| nb | 1.1.0 | MIT OR Apache-2.0 | third_party_licenses/nb-1.1.0/LICENSE-MIT; third_party_licenses/nb-1.1.0/LICENSE-APACHE |
| num-traits | 0.2.19 | MIT OR Apache-2.0 | third_party_licenses/num-traits-0.2.19/LICENSE-MIT; third_party_licenses/num-traits-0.2.19/LICENSE-APACHE |
| object | 0.37.3 | Apache-2.0 OR MIT | third_party_licenses/object-0.37.3/LICENSE-MIT; third_party_licenses/object-0.37.3/LICENSE-APACHE |
| once_cell | 1.21.4 | MIT OR Apache-2.0 | third_party_licenses/once_cell-1.21.4/LICENSE-MIT; third_party_licenses/once_cell-1.21.4/LICENSE-APACHE |
| openssl-probe | 0.1.6 | MIT/Apache-2.0 | third_party_licenses/openssl-probe-0.1.6/LICENSE-MIT; third_party_licenses/openssl-probe-0.1.6/LICENSE-APACHE |
| paste | 1.0.15 | MIT OR Apache-2.0 | third_party_licenses/paste-1.0.15/LICENSE-MIT; third_party_licenses/paste-1.0.15/LICENSE-APACHE |
| percent-encoding | 2.3.2 | MIT OR Apache-2.0 | third_party_licenses/percent-encoding-2.3.2/LICENSE-MIT; third_party_licenses/percent-encoding-2.3.2/LICENSE-APACHE |
| pin-project-lite | 0.2.19 | Apache-2.0 OR MIT | third_party_licenses/pin-project-lite-0.2.19/LICENSE-MIT; third_party_licenses/pin-project-lite-0.2.19/LICENSE-APACHE |
| portable-atomic | 1.15.0 | Apache-2.0 OR MIT | third_party_licenses/portable-atomic-1.15.0/LICENSE-MIT; third_party_licenses/portable-atomic-1.15.0/LICENSE-APACHE |
| portable-atomic-util | 0.2.8 | Apache-2.0 OR MIT | third_party_licenses/portable-atomic-util-0.2.8/LICENSE-MIT; third_party_licenses/portable-atomic-util-0.2.8/LICENSE-APACHE |
| potential_utf | 0.1.6 | Unicode-3.0 | third_party_licenses/potential_utf-0.1.6/LICENSE |
| proc-macro-crate | 3.5.0 | MIT OR Apache-2.0 | third_party_licenses/proc-macro-crate-3.5.0/LICENSE-MIT; third_party_licenses/proc-macro-crate-3.5.0/LICENSE-APACHE |
| proc-macro2 | 1.0.107 | MIT OR Apache-2.0 | third_party_licenses/proc-macro2-1.0.107/LICENSE-MIT; third_party_licenses/proc-macro2-1.0.107/LICENSE-APACHE |
| quote | 1.0.47 | MIT OR Apache-2.0 | third_party_licenses/quote-1.0.47/LICENSE-MIT; third_party_licenses/quote-1.0.47/LICENSE-APACHE |
| rand_core | 0.10.1 | MIT OR Apache-2.0 | third_party_licenses/rand_core-0.10.1/LICENSE-MIT; third_party_licenses/rand_core-0.10.1/LICENSE-APACHE |
| rand_core | 0.6.4 | MIT OR Apache-2.0 | third_party_licenses/rand_core-0.6.4/LICENSE-MIT; third_party_licenses/rand_core-0.6.4/LICENSE-APACHE |
| rand_core | 0.9.5 | MIT OR Apache-2.0 | third_party_licenses/rand_core-0.9.5/LICENSE-MIT; third_party_licenses/rand_core-0.9.5/LICENSE-APACHE |
| ring | 0.17.14 | Apache-2.0 AND ISC | third_party_licenses/ring-0.17.14/LICENSE-other-bits; third_party_licenses/ring-0.17.14/LICENSE-BoringSSL; third_party_licenses/ring-0.17.14/LICENSE |
| riscv | 0.15.0 | ISC | See upstream package |
| riscv-macros | 0.3.0 | MIT OR Apache-2.0 | See upstream package |
| riscv-pac | 0.2.0 | ISC | See upstream package |
| riscv-rt | 0.16.0 | ISC | See upstream package |
| riscv-rt-macros | 0.6.1 | MIT OR Apache-2.0 | See upstream package |
| riscv-target-parser | 0.1.3 | ISC | See upstream package |
| rustls | 0.23.49 | Apache-2.0 OR ISC OR MIT | third_party_licenses/rustls-0.23.49/LICENSE-MIT; third_party_licenses/rustls-0.23.49/LICENSE-ISC; third_party_licenses/rustls-0.23.49/LICENSE-APACHE |
| rustls-native-certs | 0.7.3 | Apache-2.0 OR ISC OR MIT | third_party_licenses/rustls-native-certs-0.7.3/LICENSE-MIT; third_party_licenses/rustls-native-certs-0.7.3/LICENSE-ISC; third_party_licenses/rustls-native-certs-0.7.3/LICENSE-APACHE; third_party_licenses/rustls-native-certs-0.7.3/LICENSE |
| rustls-pemfile | 2.2.0 | Apache-2.0 OR ISC OR MIT | third_party_licenses/rustls-pemfile-2.2.0/LICENSE-MIT; third_party_licenses/rustls-pemfile-2.2.0/LICENSE-ISC; third_party_licenses/rustls-pemfile-2.2.0/LICENSE-APACHE; third_party_licenses/rustls-pemfile-2.2.0/LICENSE |
| rustls-pki-types | 1.16.0 | MIT OR Apache-2.0 | third_party_licenses/rustls-pki-types-1.16.0/LICENSE-MIT; third_party_licenses/rustls-pki-types-1.16.0/LICENSE-APACHE |
| rustls-webpki | 0.103.17 | ISC | third_party_licenses/rustls-webpki-0.103.17/LICENSE |
| rustversion | 1.0.23 | MIT OR Apache-2.0 | third_party_licenses/rustversion-1.0.23/LICENSE-MIT; third_party_licenses/rustversion-1.0.23/LICENSE-APACHE |
| ryu | 1.0.23 | Apache-2.0 OR BSL-1.0 | third_party_licenses/ryu-1.0.23/LICENSE-BOOST; third_party_licenses/ryu-1.0.23/LICENSE-APACHE |
| schannel | 0.1.31 | See crates.io package; source not needed in this build | not copied (not installed) |
| sdio | 0.5.4 | MIT OR Apache-2.0 | See upstream package |
| security-framework | 2.11.1 | See crates.io package; source not needed in this build | not copied (not installed) |
| security-framework-sys | 2.17.0 | See crates.io package; source not needed in this build | not copied (not installed) |
| serde | 1.0.230 | MIT OR Apache-2.0 | third_party_licenses/serde-1.0.230/LICENSE-MIT; third_party_licenses/serde-1.0.230/LICENSE-APACHE |
| serde_core | 1.0.230 | MIT OR Apache-2.0 | third_party_licenses/serde_core-1.0.230/LICENSE-MIT; third_party_licenses/serde_core-1.0.230/LICENSE-APACHE |
| serde_derive | 1.0.230 | MIT OR Apache-2.0 | third_party_licenses/serde_derive-1.0.230/LICENSE-MIT; third_party_licenses/serde_derive-1.0.230/LICENSE-APACHE |
| serde_json | 1.0.157 | MIT OR Apache-2.0 | third_party_licenses/serde_json-1.0.157/LICENSE-MIT; third_party_licenses/serde_json-1.0.157/LICENSE-APACHE |
| serde_yaml | 0.9.34+deprecated | MIT OR Apache-2.0 | third_party_licenses/serde_yaml-0.9.34+deprecated/LICENSE-MIT; third_party_licenses/serde_yaml-0.9.34+deprecated/LICENSE-APACHE |
| sha2 | 0.10.9 | MIT OR Apache-2.0 | third_party_licenses/sha2-0.10.9/LICENSE-MIT; third_party_licenses/sha2-0.10.9/LICENSE-APACHE |
| sha2 | 0.11.3 | MIT OR Apache-2.0 | third_party_licenses/sha2-0.11.3/LICENSE-MIT; third_party_licenses/sha2-0.11.3/LICENSE-APACHE |
| shlex | 2.0.1 | MIT OR Apache-2.0 | third_party_licenses/shlex-2.0.1/LICENSE-MIT; third_party_licenses/shlex-2.0.1/LICENSE-APACHE |
| simd-adler32 | 0.3.10 | MIT | third_party_licenses/simd-adler32-0.3.10/LICENSE.md |
| smallvec | 1.16.6 | MIT OR Apache-2.0 | third_party_licenses/smallvec-1.16.6/LICENSE-MIT; third_party_licenses/smallvec-1.16.6/LICENSE-APACHE |
| somni-expr | 0.3.2 | MIT OR Apache-2.0 | third_party_licenses/somni-expr-0.3.2/LICENSE-MIT; third_party_licenses/somni-expr-0.3.2/LICENSE-APACHE |
| somni-parser | 0.3.1 | MIT OR Apache-2.0 | third_party_licenses/somni-parser-0.3.1/LICENSE-MIT; third_party_licenses/somni-parser-0.3.1/LICENSE-APACHE |
| somni-template | 0.3.2 | MIT OR Apache-2.0 | See upstream package |
| stable_deref_trait | 1.2.1 | MIT OR Apache-2.0 | third_party_licenses/stable_deref_trait-1.2.1/LICENSE-MIT; third_party_licenses/stable_deref_trait-1.2.1/LICENSE-APACHE |
| static_cell | 2.1.1 | MIT OR Apache-2.0 | third_party_licenses/static_cell-2.1.1/LICENSE-MIT; third_party_licenses/static_cell-2.1.1/LICENSE-APACHE |
| strsim | 0.11.1 | MIT | third_party_licenses/strsim-0.11.1/LICENSE |
| strum | 0.27.2 | MIT | third_party_licenses/strum-0.27.2/LICENSE |
| strum_macros | 0.27.2 | MIT | third_party_licenses/strum_macros-0.27.2/LICENSE |
| subtle | 2.6.1 | BSD-3-Clause | third_party_licenses/subtle-2.6.1/LICENSE |
| syn | 2.0.119 | MIT OR Apache-2.0 | third_party_licenses/syn-2.0.119/LICENSE-MIT; third_party_licenses/syn-2.0.119/LICENSE-APACHE |
| syn | 3.0.10 | MIT OR Apache-2.0 | third_party_licenses/syn-3.0.10/LICENSE-MIT; third_party_licenses/syn-3.0.10/LICENSE-APACHE |
| synstructure | 0.14.0 | MIT | third_party_licenses/synstructure-0.14.0/LICENSE |
| termcolor | 1.4.1 | Unlicense OR MIT | third_party_licenses/termcolor-1.4.1/LICENSE-MIT; third_party_licenses/termcolor-1.4.1/COPYING |
| tiny_http | 0.12.0 | MIT OR Apache-2.0 | third_party_licenses/tiny_http-0.12.0/LICENSE-MIT; third_party_licenses/tiny_http-0.12.0/LICENSE-APACHE |
| tinystr | 0.8.5 | Unicode-3.0 | third_party_licenses/tinystr-0.8.5/LICENSE |
| toml_datetime | 1.1.3+spec-1.1.0 | MIT OR Apache-2.0 | third_party_licenses/toml_datetime-1.1.3+spec-1.1.0/LICENSE-MIT; third_party_licenses/toml_datetime-1.1.3+spec-1.1.0/LICENSE-APACHE |
| toml_edit | 0.25.21+spec-1.1.0 | MIT OR Apache-2.0 | third_party_licenses/toml_edit-0.25.21+spec-1.1.0/LICENSE-MIT; third_party_licenses/toml_edit-0.25.21+spec-1.1.0/LICENSE-APACHE |
| toml_parser | 1.1.7+spec-1.1.0 | MIT OR Apache-2.0 | third_party_licenses/toml_parser-1.1.7+spec-1.1.0/LICENSE-MIT; third_party_licenses/toml_parser-1.1.7+spec-1.1.0/LICENSE-APACHE |
| typenum | 1.20.1 | MIT OR Apache-2.0 | third_party_licenses/typenum-1.20.1/LICENSE-MIT; third_party_licenses/typenum-1.20.1/LICENSE-APACHE; third_party_licenses/typenum-1.20.1/LICENSE |
| ufmt-write | 0.1.0 | MIT OR Apache-2.0 | See upstream package |
| unicode-ident | 1.0.27 | (MIT OR Apache-2.0) AND Unicode-3.0 | third_party_licenses/unicode-ident-1.0.27/LICENSE-UNICODE; third_party_licenses/unicode-ident-1.0.27/LICENSE-MIT; third_party_licenses/unicode-ident-1.0.27/LICENSE-APACHE |
| unsafe-libyaml | 0.2.11 | MIT | third_party_licenses/unsafe-libyaml-0.2.11/LICENSE-MIT |
| untrusted | 0.9.0 | ISC | third_party_licenses/untrusted-0.9.0/LICENSE.txt |
| ureq | 2.12.1 | MIT OR Apache-2.0 | third_party_licenses/ureq-2.12.1/LICENSE-MIT; third_party_licenses/ureq-2.12.1/LICENSE-APACHE |
| url | 2.5.9 | MIT OR Apache-2.0 | third_party_licenses/url-2.5.9/LICENSE-MIT; third_party_licenses/url-2.5.9/LICENSE-APACHE |
| utf8_iter | 1.1.0 | Apache-2.0 OR MIT | third_party_licenses/utf8_iter-1.1.0/LICENSE-MIT; third_party_licenses/utf8_iter-1.1.0/LICENSE-APACHE |
| utf_types | 1.0.0 | Apache-2.0 OR MIT | third_party_licenses/utf_types-1.0.0/LICENSE-MIT; third_party_licenses/utf_types-1.0.0/LICENSE-APACHE |
| vcell | 0.1.3 | MIT OR Apache-2.0 | third_party_licenses/vcell-0.1.3/LICENSE-MIT; third_party_licenses/vcell-0.1.3/LICENSE-APACHE |
| version_check | 0.9.5 | MIT/Apache-2.0 | third_party_licenses/version_check-0.9.5/LICENSE-MIT; third_party_licenses/version_check-0.9.5/LICENSE-APACHE |
| void | 1.0.2 | MIT | See upstream package |
| wasi | 0.11.1+wasi-snapshot-preview1 | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | third_party_licenses/wasi-0.11.1+wasi-snapshot-preview1/LICENSE-MIT; third_party_licenses/wasi-0.11.1+wasi-snapshot-preview1/LICENSE-Apache-2.0_WITH_LLVM-exception; third_party_licenses/wasi-0.11.1+wasi-snapshot-preview1/LICENSE-APACHE |
| webpki-roots | 0.26.11 | CDLA-Permissive-2.0 | third_party_licenses/webpki-roots-0.26.11/LICENSE |
| webpki-roots | 1.0.12 | CDLA-Permissive-2.0 | third_party_licenses/webpki-roots-1.0.12/LICENSE |
| winapi-util | 0.1.11 | Unlicense OR MIT | third_party_licenses/winapi-util-0.1.11/LICENSE-MIT; third_party_licenses/winapi-util-0.1.11/COPYING |
| windows-link | 0.2.1 | MIT OR Apache-2.0 | third_party_licenses/windows-link-0.2.1/license-mit; third_party_licenses/windows-link-0.2.1/license-apache-2.0 |
| windows-sys | 0.52.0 | MIT OR Apache-2.0 | third_party_licenses/windows-sys-0.52.0/license-mit; third_party_licenses/windows-sys-0.52.0/license-apache-2.0 |
| windows-sys | 0.61.2 | MIT OR Apache-2.0 | third_party_licenses/windows-sys-0.61.2/license-mit; third_party_licenses/windows-sys-0.61.2/license-apache-2.0 |
| windows-targets | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows-targets-0.52.6/license-mit; third_party_licenses/windows-targets-0.52.6/license-apache-2.0 |
| windows_aarch64_gnullvm | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_aarch64_gnullvm-0.52.6/license-mit; third_party_licenses/windows_aarch64_gnullvm-0.52.6/license-apache-2.0 |
| windows_aarch64_msvc | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_aarch64_msvc-0.52.6/license-mit; third_party_licenses/windows_aarch64_msvc-0.52.6/license-apache-2.0 |
| windows_i686_gnu | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_i686_gnu-0.52.6/license-mit; third_party_licenses/windows_i686_gnu-0.52.6/license-apache-2.0 |
| windows_i686_gnullvm | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_i686_gnullvm-0.52.6/license-mit; third_party_licenses/windows_i686_gnullvm-0.52.6/license-apache-2.0 |
| windows_i686_msvc | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_i686_msvc-0.52.6/license-mit; third_party_licenses/windows_i686_msvc-0.52.6/license-apache-2.0 |
| windows_x86_64_gnu | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_x86_64_gnu-0.52.6/license-mit; third_party_licenses/windows_x86_64_gnu-0.52.6/license-apache-2.0 |
| windows_x86_64_gnullvm | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_x86_64_gnullvm-0.52.6/license-mit; third_party_licenses/windows_x86_64_gnullvm-0.52.6/license-apache-2.0 |
| windows_x86_64_msvc | 0.52.6 | MIT OR Apache-2.0 | third_party_licenses/windows_x86_64_msvc-0.52.6/license-mit; third_party_licenses/windows_x86_64_msvc-0.52.6/license-apache-2.0 |
| winnow | 1.0.5 | MIT | third_party_licenses/winnow-1.0.5/LICENSE-MIT |
| writeable | 0.6.4 | Unicode-3.0 | third_party_licenses/writeable-0.6.4/LICENSE |
| xtensa-lx | 0.13.0 | MIT OR Apache-2.0 | See upstream package |
| xtensa-lx-rt | 0.23.0 | MIT OR Apache-2.0 | See upstream package |
| xtensa-lx-rt-proc-macros | 0.5.0 | MIT OR Apache-2.0 | See upstream package |
| yoke | 0.8.4 | Unicode-3.0 | third_party_licenses/yoke-0.8.4/LICENSE |
| yoke-derive | 0.8.4 | Unicode-3.0 | third_party_licenses/yoke-derive-0.8.4/LICENSE |
| zerofrom | 0.1.8 | Unicode-3.0 | third_party_licenses/zerofrom-0.1.8/LICENSE |
| zerofrom-derive | 0.1.8 | Unicode-3.0 | third_party_licenses/zerofrom-derive-0.1.8/LICENSE |
| zeroize | 1.9.2 | Apache-2.0 OR MIT | third_party_licenses/zeroize-1.9.2/LICENSE-MIT; third_party_licenses/zeroize-1.9.2/LICENSE-APACHE |
| zerotrie | 0.2.5 | Unicode-3.0 | third_party_licenses/zerotrie-0.2.5/LICENSE |
| zerovec | 0.11.9 | Unicode-3.0 | third_party_licenses/zerovec-0.11.9/LICENSE |
| zerovec-derive | 0.11.7 | Unicode-3.0 | third_party_licenses/zerovec-derive-0.11.7/LICENSE |
| zlib-rs | 0.6.9 | Zlib | third_party_licenses/zlib-rs-0.6.9/LICENSE |
| zmij | 1.0.23 | MIT | third_party_licenses/zmij-1.0.23/LICENSE-MIT |
