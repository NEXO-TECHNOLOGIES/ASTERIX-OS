//! ASTERIX OS — Real TCP Idle-RAM Tensor & Object Pool Mesh
//! Enables machines with unused system memory to serve a bounded RAM-backed
//! key-value store over TCP so companion nodes can offload large AI weights,
//! tensor slices, or intermediate caches over LAN/VPN.
//!
//! Honest Architecture Note:
//!   TCP RAM pooling provides network-backed object/tensor caching (not CPU
//!   L1/DDR cache-coherent memory). Bounded by user `--max-mb` quota with
//!   automatic eviction so the donor machine remains smooth.

use std::collections::{HashMap, VecDeque};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::thread;

pub const DEFAULT_RAM_POOL_PORT: u16 = 9450;

struct RamPoolState {
    max_bytes: usize,
    used_bytes: usize,
    entries: HashMap<String, Vec<u8>>,
    lru_order: VecDeque<String>,
}

impl RamPoolState {
    fn new(max_mb: usize) -> Self {
        Self {
            max_bytes: max_mb.saturating_mul(1024 * 1024).max(1024 * 1024),
            used_bytes: 0,
            entries: HashMap::new(),
            lru_order: VecDeque::new(),
        }
    }

    fn put(&mut self, key: String, val: Vec<u8>) -> Result<(), &'static str> {
        if val.len() > self.max_bytes {
            return Err("ERR_TOO_LARGE");
        }
        if let Some(old) = self.entries.remove(&key) {
            self.used_bytes = self.used_bytes.saturating_sub(old.len());
            self.lru_order.retain(|k| k != &key);
        }
        while self.used_bytes + val.len() > self.max_bytes {
            if let Some(evict_key) = self.lru_order.pop_front() {
                if let Some(removed) = self.entries.remove(&evict_key) {
                    self.used_bytes = self.used_bytes.saturating_sub(removed.len());
                }
            } else {
                break;
            }
        }
        self.used_bytes += val.len();
        self.lru_order.push_back(key.clone());
        self.entries.insert(key, val);
        Ok(())
    }

    fn get(&mut self, key: &str) -> Option<Vec<u8>> {
        if let Some(v) = self.entries.get(key).cloned() {
            self.lru_order.retain(|k| k != key);
            self.lru_order.push_back(key.to_string());
            Some(v)
        } else {
            None
        }
    }
}

fn handle_client(stream: TcpStream, state: Arc<Mutex<RamPoolState>>) {
    let mut reader = match stream.try_clone() {
        Ok(s) => BufReader::new(s),
        Err(_) => return,
    };
    let mut writer = stream;

    let mut line = String::new();
    while reader.read_line(&mut line).unwrap_or(0) > 0 {
        let trimmed = line.trim();
        let parts: Vec<&str> = trimmed.split_whitespace().collect();
        match parts.as_slice() {
            ["STAT"] => {
                let st = state.lock().unwrap();
                let resp = format!(
                    "OK KEYS={} USED_BYTES={} MAX_BYTES={}\n",
                    st.entries.len(),
                    st.used_bytes,
                    st.max_bytes
                );
                let _ = writer.write_all(resp.as_bytes());
            }
            ["PUT", key, len_str] => {
                if let Ok(sz) = len_str.parse::<usize>() {
                    if sz > 64 * 1024 * 1024 {
                        let _ = writer.write_all(b"ERR_CHUNK_LIMIT\n");
                    } else {
                        let mut buf = vec![0u8; sz];
                        if reader.read_exact(&mut buf).is_ok() {
                            let mut st = state.lock().unwrap();
                            match st.put((*key).to_string(), buf) {
                                Ok(()) => { let _ = writer.write_all(b"OK\n"); }
                                Err(e) => { let _ = writer.write_all(format!("{}\n", e).as_bytes()); }
                            }
                        } else {
                            let _ = writer.write_all(b"ERR_EOF\n");
                            break;
                        }
                    }
                } else {
                    let _ = writer.write_all(b"ERR_SIZE\n");
                }
            }
            ["GET", key] => {
                let mut st = state.lock().unwrap();
                if let Some(data) = st.get(key) {
                    let hdr = format!("VALUE {}\n", data.len());
                    let _ = writer.write_all(hdr.as_bytes());
                    let _ = writer.write_all(&data);
                    let _ = writer.write_all(b"\n");
                } else {
                    let _ = writer.write_all(b"NOT_FOUND\n");
                }
            }
            ["QUIT"] => {
                let _ = writer.write_all(b"BYE\n");
                break;
            }
            _ => {
                let _ = writer.write_all(b"ERR_CMD\n");
            }
        }
        line.clear();
    }
}

pub fn serve_ram_pool(bind_addr: &str, port: u16, max_mb: usize) {
    let addr = format!("{}:{}", bind_addr, port);
    let listener = match TcpListener::bind(&addr) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("  [!] Failed to bind RAM pool on {}: {}", addr, e);
            return;
        }
    };
    let state = Arc::new(Mutex::new(RamPoolState::new(max_mb)));
    println!("  [OK] ASTERIX Idle-RAM Tensor/Object Mesh ONLINE at {}", addr);
    println!("       Quota: {} MB (LRU Eviction) | Protocol: PUT/GET/STAT", max_mb);

    for conn in listener.incoming() {
        if let Ok(stream) = conn {
            let st_clone = state.clone();
            thread::spawn(move || handle_client(stream, st_clone));
        }
    }
}

pub fn client_put(addr: &str, key: &str, data: &[u8]) -> Result<String, String> {
    let mut stream = TcpStream::connect(addr).map_err(|e| e.to_string())?;
    let hdr = format!("PUT {} {}\n", key, data.len());
    stream.write_all(hdr.as_bytes()).map_err(|e| e.to_string())?;
    stream.write_all(data).map_err(|e| e.to_string())?;
    stream.write_all(b"\n").map_err(|e| e.to_string())?;
    let mut reader = BufReader::new(stream);
    let mut resp = String::new();
    reader.read_line(&mut resp).map_err(|e| e.to_string())?;
    Ok(resp.trim().to_string())
}

pub fn client_get(addr: &str, key: &str) -> Result<Vec<u8>, String> {
    let mut stream = TcpStream::connect(addr).map_err(|e| e.to_string())?;
    stream.write_all(format!("GET {}\n", key).as_bytes()).map_err(|e| e.to_string())?;
    let mut reader = BufReader::new(stream);
    let mut hdr = String::new();
    reader.read_line(&mut hdr).map_err(|e| e.to_string())?;
    let trimmed = hdr.trim();
    if let Some(len_s) = trimmed.strip_prefix("VALUE ") {
        let len = len_s.parse::<usize>().map_err(|e| e.to_string())?;
        let mut buf = vec![0u8; len];
        reader.read_exact(&mut buf).map_err(|e| e.to_string())?;
        Ok(buf)
    } else {
        Err(trimmed.to_string())
    }
}

pub fn client_stat(addr: &str) -> Result<String, String> {
    let mut stream = TcpStream::connect(addr).map_err(|e| e.to_string())?;
    stream.write_all(b"STAT\n").map_err(|e| e.to_string())?;
    let mut reader = BufReader::new(stream);
    let mut resp = String::new();
    reader.read_line(&mut resp).map_err(|e| e.to_string())?;
    Ok(resp.trim().to_string())
}
