# Tugas 4: Apache HTTPS (OpenSSL) & Analisis Paket HTTP (80) vs HTTPS (443)

Setup Docker berisi **Apache HTTP Server + OpenSSL** yang membuka port **80 (HTTP plaintext)** dan **443 (HTTPS terenkripsi TLS)** secara bersamaan untuk keperluan demo perbandingan capture **Wireshark**, port scanning **Nmap**, dan akses jarak jauh via **Tailscale**.

## Struktur Folder

- `Dockerfile`: build image `httpd:2.4-alpine`, install `openssl`, generate sertifikat self-signed RSA 2048-bit, aktifkan `mod_ssl` + `mod_cgid`, dan validasi config dengan `httpd -t`.
- `docker-compose.yml`: menjalankan container `jarkom-apache-https` di port `80` dan `443`.
- `apache/vhosts.conf`: konfigurasi VirtualHost port 80 (tanpa redirect ke HTTPS agar HTTP bisa di-capture) dan port 443 (SSL/TLS).
- `www/index.html`: halaman web uji coba dengan deteksi protokol aktif dan form POST dummy.
- `cgi-bin/login.sh`: handler POST ringan (`/bin/sh`) agar request form mengirim payload body dan membalas `200 OK`.
- `test_demo.ps1`: skrip self-check otomatis untuk memastikan HTTP, HTTPS, POST form, dan sertifikat OpenSSL aktif.
- `PANDUAN_DEMO_TIM.md`: panduan operasional tim (pembagian peran 4 orang, langkah demo urut di PC Lt. 9, Tailscale, troubleshooting, dan kisi-kisi Q&A dosen).

---

## 1. Jalankan & Matikan Container (SOP Gantian Kelompok di PC Lt. 9)

### Menyalakan server saat giliran demo
Pastikan server kelompok sebelumnya sudah dimatikan (port 80 dan 443 kosong), lalu jalankan dari folder `tugas-4/`:

```bash
docker compose up -d --build
```

Verifikasi cepat (opsional, dari PowerShell):

```powershell
.\test_demo.ps1
```

### Mematikan server setelah selesai demo
Wajib dijalankan agar port `80` dan `443` tidak bentrok dengan kelompok berikutnya:

```bash
docker compose down
```

---

## 2. Cek / Generate Ulang Sertifikat OpenSSL

Sertifikat otomatis dibuat saat `docker compose up --build`. Untuk menunjukkan detail sertifikat ke dosen:

```bash
docker exec jarkom-apache-https openssl x509 -in /usr/local/apache2/conf/server.crt -noout -text | head -n 20
```

Jika dosen meminta generate ulang sertifikat langsung di tempat (misalnya dengan IP Tailscale atau IP LAN tertentu, ganti `<IP_SERVER>`):

```bash
docker exec jarkom-apache-https openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /usr/local/apache2/conf/server.key \
  -out /usr/local/apache2/conf/server.crt \
  -subj "/C=ID/ST=JawaTimur/L=Surabaya/O=JARKOMLAN/OU=Tugas4/CN=<IP_SERVER>" \
  -addext "subjectAltName=IP:<IP_SERVER>,DNS:localhost"
docker restart jarkom-apache-https
```

---

## 3. Pengujian dari Client (Nmap + Wireshark)

Ganti `<IP_SERVER>` dengan IP VM/PC server (atau IP Tailscale jika uji dari laptop sendiri).

### A. Port Scanning dengan Nmap
Jalankan dari terminal Client untuk membuktikan port 80 dan 443 terbuka beserta service Apache dan info SSL-nya:

```bash
nmap -sV -p 80,443 <IP_SERVER>
```

Hasil yang diharapkan:
- `80/tcp   open  http      Apache httpd`
- `443/tcp  open  ssl/http  Apache httpd`

### B. Perbandingan Capture Wireshark (Port 80 vs Port 443)
1. Buka **Wireshark** di Client, pilih interface jaringan yang mengarah ke server (Ethernet/Wi-Fi untuk LAN lab, atau `Tailscale` jika lewat Tailscale, atau `Npcap Loopback Adapter` jika tes lokal di satu PC).
2. Pasang display filter berikut di kolom filter Wireshark:
   ```text
   tcp.port == 80 || tcp.port == 443
   ```
3. **Uji HTTP (Port 80):**
   - Buka `http://<IP_SERVER>/` di browser.
   - Isi form dummy (misal `username`: `admin_demo`, `password`: `rahasia123`) lalu klik **Kirim Data Uji**.
   - Di Wireshark, cari paket `POST /cgi-bin/login.sh HTTP/1.1` (bisa filter `http`), klik kanan -> **Follow -> HTTP Stream**.
   - **Bukti:** Header, URL, dan isi `username=admin_demo&password=rahasia123` terbaca jelas (*plaintext*).
4. **Uji HTTPS (Port 443):**
   - Buka `https://<IP_SERVER>/` di browser (klik *Advanced -> Proceed* karena sertifikat self-signed).
   - Isi form dummy yang sama lalu klik **Kirim Data Uji**.
   - Di Wireshark, filter `tls && tcp.port == 443`, cari paket `Application Data`, klik kanan -> **Follow -> TCP Stream**.
   - **Bukti:** Hanya terlihat proses *TLS Handshake* (Client Hello, Server Hello, Certificate) dan data terenkripsi acak. Username dan password tidak dapat dibaca.

---

## 4. Uji Coba dari Laptop Sendiri via Tailscale

1. Pastikan **Tailscale** aktif dan login di PC Server Lt. 9 maupun laptop pribadimu (dalam tailnet yang sama atau shared device).
2. Cek IP Tailscale server (format `100.x.y.z`):
   ```bash
   tailscale ip -4
   ```
3. Dari laptopmu, akses `http://100.x.y.z/` dan `https://100.x.y.z/`, lalu jalankan Nmap dan Wireshark (pilih interface **Tailscale**) ke IP tersebut.
4. Untuk tes skrip otomatis dari laptopmu ke server Tailscale:
   ```powershell
   .\test_demo.ps1 -TargetHost 100.x.y.z
   ```
