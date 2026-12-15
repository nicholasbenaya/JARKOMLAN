FROM httpd:2.4-alpine

# Install OpenSSL inside the container so cert generation works on any host (including lab PC)
RUN apk add --no-cache openssl \
 && openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /usr/local/apache2/conf/server.key \
    -out /usr/local/apache2/conf/server.crt \
    -subj "/C=ID/ST=JawaTimur/L=Surabaya/O=JARKOMLAN/OU=Tugas4/CN=jarkomlan.local" \
    -addext "subjectAltName=DNS:localhost,DNS:jarkomlan.local,IP:127.0.0.1" \
 && chmod 600 /usr/local/apache2/conf/server.key

# Enable SSL, session cache, and CGI (cgid for event MPM)
RUN sed -i \
    -e 's/^[[:space:]]*#\(LoadModule ssl_module modules\/mod_ssl.so\)/\1/' \
    -e 's/^[[:space:]]*#\(LoadModule socache_shmcb_module modules\/mod_socache_shmcb.so\)/\1/' \
    -e 's/^[[:space:]]*#\(LoadModule cgid_module modules\/mod_cgid.so\)/\1/' \
    /usr/local/apache2/conf/httpd.conf \
 && printf '\nInclude conf/extra/vhosts.conf\n' >> /usr/local/apache2/conf/httpd.conf

COPY apache/vhosts.conf /usr/local/apache2/conf/extra/vhosts.conf
COPY www/ /usr/local/apache2/htdocs/
COPY cgi-bin/ /usr/local/apache2/cgi-bin/

# Strip CRLF if built from Windows so POSIX /bin/sh CGI runs cleanly
RUN sed -i 's/\r$//' /usr/local/apache2/cgi-bin/login.sh \
 && chmod +x /usr/local/apache2/cgi-bin/login.sh \
 && httpd -t

EXPOSE 80 443
