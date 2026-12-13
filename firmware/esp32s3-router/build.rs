fn main() {
    println!("cargo:rerun-if-changed=../../models/router-int8.bin");
    let target = std::env::var("TARGET").unwrap_or_default();
    if target == "xtensa-esp32s3-none-elf" {
        println!("cargo:rustc-link-arg=-Tlinkall.x");
        println!("cargo:rustc-link-arg=-Wl,-Map=esp32s3-router.map");
    }
}
