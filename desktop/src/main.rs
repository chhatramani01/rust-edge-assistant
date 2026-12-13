fn main() {
    if let Err(error) = edge_assistant_desktop::run() {
        eprintln!("edge-assistant: {error}");
        std::process::exit(1);
    }
}
