# Panduan Demo Tim: Tugas 4 (Apache HTTPS + OpenSSL + Wireshark + Nmap)

Panduan singkat ini dibuat supaya seluruh anggota kelompok bisa langsung menjalankan, menguji, dan mendemokan **Tugas 4** di komputer lab Lt. 9 maupun dari laptop masing-masing via **Tailscale**.

**Anggota Kelompok:**
1. Nicholas Benaya (`5024241050`)
2. Dzaky Haady (`5024241076`)
3. Alvis Shohan Fawwaz Nizar (`5024241019`)
4. Muhammad Sayyid Tsabit (`5024241013`)

---

## 1. Gambaran Singkat Demo

Saat demo di lab Lt. 9, ada 2 bagian yang ditunjukkan:
1. **Reverse Proxy** (sudah ada di folder `tugas-3/`).
2. **Tugas 4 (folder `tugas-4/`)**: menjalankan container Docker berisi **Apache + OpenSSL** pada port **80 (HTTP)** dan **443 (HTTPS)**, lalu membuktikan lewat **Nmap** dan **Wireshark** bahwa trafik HTTP terbaca (*plaintext*) sedangkan HTTPS terenkripsi (*TLS*).

```mermaid
flowchart LR
    subgraph Client["Client (VM Client Bersama / Laptop via Tailscale)"]
        Browser["Browser (HTTP & HTTPS)"]
        Nmap["Nmap Port Scan"]
        Wireshark["Wireshark Capture"]
    end

    subgraph Server["Server Kelompok (PC Lt. 9 / Docker)"]
        Apache["Container: jarkom-apache-https\nApache 2.4 + OpenSSL"]
        P80["Port 80: HTTP (Plaintext)"]
        P443["Port 443: HTTPS (TLS Self-Signed)"]
        Apache --- P80
        Apache --- P443
    end

    Browser -->|"http://IP_SERVER/"| P80
    Browser -->|"https://IP_SERVER/"| P443
    Nmap -->|"nmap -sV -p 80,443"| Apache
    Wireshark -.->|"Capture & bandingkan paket"| Browser
```

---

## 2. Persiapan Sebelum Giliran Demo

Setiap anggota yang ikut operasi (dan di PC Server Lt. 9) wajib melakukan ini sebelum demo dimulai:
1. **Ambil source repo dari GitHub** (berisi `Dockerfile`, `docker-compose.yml`, config Apache, dan halaman uji):
   - Jika belum pernah clone di perangkat tersebut (misalnya pertama kali di PC Lt. 9):
     ```bash
     git clone https://github.com/nicholasbenaya/JARKOMLAN.git
     cd JARKOMLAN/tugas-4
     ```
   - Jika sudah pernah clone sebelumnya, cukup update:
     ```bash
     cd JARKOMLAN
     git pull origin main
     cd tugas-4
     ```
   *(Catatan: perintah `docker compose up -d --build` akan membangun Docker image langsung dari `Dockerfile` di repo ini, sehingga butuh koneksi internet saat build pertama untuk mengunduh base image `httpd:2.4-alpine` dan paket `openssl`.)*
2. Pastikan tools berikut sudah siap:
   - **Di Server (PC Lt. 9 / VM Server):** Git, Docker, & Docker Compose.
   - **Di Client (VM Client / Laptop sendiri):** Browser, **Wireshark**, dan **Nmap**.
   - **Jika uji jarak jauh dari laptop pribadi ke PC Lt. 9:** **Tailscale** terpasang dan aktif di kedua perangkat.

---

## 3. Pembagian Peran Saat Demo (4 Orang)

Supaya tidak bingung saat maju di depan dosen, bagi peran berikut:

| Peran | Tugas Utama Saat Demo |
|---|---|
| **Orang 1: Operator Server (PC Lt. 9)** | Menyalakan Docker (`docker compose up -d --build`), cek IP server, tampilkan sertifikat OpenSSL jika diminta, dan **mematikan Docker (`docker compose down`) saat selesai**. |
| **Orang 2: Operator Client (Browser & Nmap)** | Menjalankan `nmap -sV -p 80,443 <IP_SERVER>`, membuka halaman HTTP & HTTPS, lalu mengirim form login dummy. |
| **Orang 3: Operator Wireshark** | Menjalankan capture paket, memasang filter port 80/443, lalu membuka *Follow HTTP Stream* (port 80) dan *Follow TCP Stream* (port 443). |
| **Orang 4: Presenter & Q&A** | Menjelaskan alur topologi, perbedaan hasil capture plaintext vs TLS terenkripsi, dan menjawab pertanyaan dosen. |

---

## 4. Langkah Demo Urut (Step-by-Step di PC Lt. 9)

### Langkah 1: Pastikan Port 80 & 443 Tidak Bentrok
Cek container Docker maupun service OS (misalnya `nginx` bawaan Ubuntu) yang sedang memakai port `80` atau `443`:
```bash
sudo ss -tlnp | grep -E ':80|:443'
docker ps
```
- Jika port `80`/`443` masih dipakai container kelompok sebelumnya, minta mereka mematikannya terlebih dahulu (`docker compose down`).
- Jika yang memakai port `80` hanya service `nginx` bawaan Ubuntu (bukan sedang dipakai kelompok lain), hentikan sementara:
  ```bash
  sudo systemctl stop nginx
  ```

### Langkah 2: Nyalakan Server Kelompok Kita
Masuk ke folder `tugas-4/` lalu jalankan container:
```bash
cd tugas-4
docker compose up -d --build
```
*(Opsional)* Cek cepat dari PowerShell untuk memastikan HTTP, HTTPS, form POST, dan sertifikat OpenSSL semuanya hijau:
```powershell
.\test_demo.ps1
```

### Langkah 3: Catat IP Server
Cari IP PC/VM server yang bisa diakses dari Client:
- **Linux / VM:** `ip -4 addr` atau `hostname -I`
- **Windows:** `ipconfig`
- **Via Tailscale:** `tailscale ip -4` (format `100.x.y.z`)

Anggap IP tersebut sebagai `<IP_SERVER>`.

### Langkah 4: Scan Port dengan Nmap (dari Client)
Jalankan perintah ini di terminal Client:
```bash
nmap -sV -p 80,443 <IP_SERVER>
```
Tunjukkan ke dosen bahwa kedua port berstatus `open`:
- `80/tcp   open  http      Apache httpd`
- `443/tcp  open  ssl/http  Apache httpd`

### Langkah 5: Capture Wireshark Port 80 (HTTP Plaintext)
1. Buka **Wireshark** di Client, pilih interface jaringan yang dipakai ke server (Ethernet/Wi-Fi lab, atau `Tailscale` jika lewat Tailscale).
2. Mulai capture, lalu ketik filter:
   ```text
   tcp.port == 80 || tcp.port == 443
   ```
3. Buka browser dan kunjungi:
   ```text
   http://<IP_SERVER>/
   ```
4. Pada **Form Uji Kirim Data (POST)**, isi kredensial dummy (contoh: `username`: `demo_http`, `password`: `rahasia123`) lalu klik **Kirim Data Uji**.
5. Kembali ke Wireshark, ubah filter menjadi `http`, klik paket `POST /cgi-bin/login.sh HTTP/1.1` -> klik kanan -> **Follow -> HTTP Stream**.
6. **Tunjukkan ke dosen:** `username=demo_http&password=rahasia123` terbaca jelas (*plaintext*).

### Langkah 6: Capture Wireshark Port 443 (HTTPS Terenkripsi)
1. Kembali ke filter `tcp.port == 80 || tcp.port == 443` (atau langsung `tls && tcp.port == 443`).
2. Di browser, klik tombol **Buka via HTTPS (Port 443)** atau kunjungi:
   ```text
   https://<IP_SERVER>/
   ```
3. Muncul peringatan keamanan browser karena sertifikat *self-signed* OpenSSL -> klik **Advanced** -> **Proceed to `<IP_SERVER>` (unsafe)**.
4. Isi form dummy yang sama (`username`: `demo_https`, `password`: `rahasia123`) lalu klik **Kirim Data Uji**.
5. Di Wireshark, klik paket `TLSv1.3` / `Application Data` pada port 443 -> klik kanan -> **Follow -> TCP Stream**.
6. **Tunjukkan ke dosen:** hanya terlihat proses *TLS Handshake* (Client Hello, Server Hello, Certificate) dan isi paket berupa karakter acak terenkripsi. Username dan password tidak dapat dibaca.

### Langkah 7: Tunjukkan Sertifikat OpenSSL (Jika Ditanya Dosen)
Jalankan di PC Server untuk menampilkan detail sertifikat yang dipakai Apache:
```bash
docker exec jarkom-apache-https openssl x509 -in /usr/local/apache2/conf/server.crt -noout -subject -issuer -dates
```

### Langkah 8 (WAJIB): Matikan Server Setelah Selesai Demo
Setelah dosen selesai menilai, **wajib matikan container** supaya kelompok berikutnya bisa memakai port `80` dan `443`:
```bash
docker compose down
```
*(Jika di Langkah 1 tadi sempat menghentikan `nginx` default lab dan lab memerlukannya aktif kembali, jalankan `sudo systemctl start nginx`.)*

---

## 5. Cara Uji Coba Mandiri (Lokal Laptop Sendiri & Remote Tailscale)

### A. Uji Lokal di Laptop Sendiri (1 Perangkat)
1. Buka **Docker Desktop** sampai statusnya *Engine running*.
2. Pastikan Wireshark sudah terpasang dengan **Npcap** (centang opsi **Support loopback traffic** saat instalasi).
3. Jalankan server dan verifikasi otomatis dari folder `tugas-4/`:
   ```powershell
   docker compose up -d --build
   .\test_demo.ps1
   ```
4. Scan port lokal dengan Nmap:
   ```powershell
   nmap -sV -p 80,443 127.0.0.1
   ```
5. Buka **Wireshark**, pilih **Adapter for loopback traffic capture**, pasang filter `tcp.port == 80 || tcp.port == 443`, lalu lakukan Langkah 5 dan 6 (akses `http://localhost/` dan `https://localhost/`).
6. Matikan kembali setelah selesai: `docker compose down`.

### B. Uji Jarak Jauh ke PC Server Lt. 9 via Tailscale & SSH
1. Install & login **Tailscale** di PC Server (Lt. 9) dan di laptop pribadimu.
2. Catat IP Tailscale PC Server (`100.x.y.z` dari `tailscale ip -4`).
3. Masuk ke PC Server lewat SSH dengan **wajib menyertakan username Linux tujuan** (jangan `ssh <IP>` saja karena Windows akan mengirim username lokal dan ditolak policy Tailscale SSH):
   ```bash
   ssh <username_linux>@<IP_TAILSCALE_SERVER>
   ```
4. Di PC Server, cek konflik port (`sudo ss -tlnp | grep -E ':80|:443'` dan `docker ps`), lalu jalankan `docker compose up -d --build` di folder `tugas-4/`.
5. Dari laptop pribadimu, ganti `<IP_SERVER>` dengan IP Tailscale server tadi:
   - Buka `http://<IP_TAILSCALE_SERVER>/` dan `https://<IP_TAILSCALE_SERVER>/` di browser.
   - Jalankan `nmap -sV -p 80,443 <IP_TAILSCALE_SERVER>`.
   - Buka Wireshark, pilih interface **Tailscale**, lalu lakukan capture Langkah 5 dan 6 di atas.
   - Jalankan tes cepat otomatis dari folder `tugas-4/`:
     ```powershell
     .\test_demo.ps1 -TargetHost <IP_TAILSCALE_SERVER>
     ```
6. Jika hasil Nmap port `443` berstatus **`filtered`** (diblokir firewall, bukan `closed`), buka port di server dengan:
   ```bash
   sudo ufw status
   sudo ufw allow 443/tcp
   ```
7. Selesai uji coba, matikan container di server (`docker compose down`).

---

## 6. Troubleshooting Cepat Saat Demo

| Masalah | Penyebab | Solusi |
|---|---|---|
| Nmap menampilkan `443/tcp closed` (dan `80/tcp open nginx`) | Paket sudah tembus firewall, tetapi container Apache HTTPS belum menyala di port 443 dan Nginx masih memegang port 80. | SSH ke server, cek `sudo ss -tlnp \| grep -E ':80\|:443'` dan `docker ps`. Hentikan `nginx` hanya jika bukan milik kelompok lain (`sudo systemctl stop nginx`), lalu jalankan `docker compose up -d --build`. |
| `tailscale: tailnet policy does not permit you to SSH as user "..."` | Menjalankan `ssh <IP>` tanpa username, sehingga SSH mengirim username lokal Windows/OS. | Sertakan username Linux server di depan `@`, contoh: `ssh jarkomlan@<IP_TAILSCALE_SERVER>`. Jika tetap ditolak, minta admin tailnet mengizinkan user tersebut. |
| `Bind for 0.0.0.0:80 failed: port is already allocated` | Port `80` atau `443` masih dipakai container/aplikasi lain (kelompok sebelumnya, `nginx` Ubuntu, atau Nginx Tugas 3). | Cek `docker ps` dan `sudo ss -tlnp \| grep -E ':80\|:443'`. Matikan container lain (`docker compose down` / `docker stop`) atau pakai port sementara (misal `8080:80` & `8443:443`) jika hanya latihan. |
| Browser muncul *Your connection is not private* saat buka HTTPS | Normal, karena sertifikat dibuat sendiri (*self-signed*) dengan OpenSSL, bukan dari CA publik. | Klik **Advanced** -> **Proceed**. Enkripsi TLS tetap berjalan normal. |
| Wireshark kosong / tidak menangkap paket | Interface yang dipilih di Wireshark salah. | Hentikan capture, pilih ulang interface yang tepat (`Ethernet`/`Wi-Fi` untuk LAN, `Tailscale` untuk VPN Tailscale, `Adapter for loopback traffic capture` untuk uji lokal `127.0.0.1`). |
| Form POST di HTTP atau HTTPS error `500` | Line ending `cgi-bin/login.sh` berubah atau permission belum executable. | Jalankan ulang `docker compose up -d --build --force-recreate` (Dockerfile otomatis membersihkan CRLF dan `chmod +x`). |

---

## 7. Ringkasan Jawaban Jika Ditanya Dosen

1. **Kenapa HTTPS tetap aman meski browser memberi peringatan "Not Secure" pada self-signed certificate?**
   Karena peringatan browser hanya menandakan penerbit sertifikat (CA) belum terdaftar secara publik. Proses enkripsi TLS (pertukaran kunci dan enkripsi payload) tetap berjalan penuh, terbukti dari capture Wireshark port 443 yang seluruh isinya terenkripsi.
2. **Apa perbedaan utama hasil capture Wireshark port 80 dan 443?**
   Pada port 80 (HTTP), data dikirim tanpa enkripsi sehingga metode request, URL, header, serta isi body POST (`username` & `password`) terlihat langsung dalam format *plaintext*. Pada port 443 (HTTPS), diawali *TLS Handshake* lalu seluruh data HTTP dibungkus sebagai *Encrypted Application Data*.
3. **Kenapa port 80 tidak otomatis di-redirect ke port 443?**
   Disengaja dalam konfigurasi `apache/vhosts.conf` agar saat demo kita bisa membandingkan paket HTTP asli di port 80 dan paket HTTPS di port 443 secara langsung.
