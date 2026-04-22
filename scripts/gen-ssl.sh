#!/bin/bash
# Genera certificado SSL autofirmado válido por 2 años
mkdir -p certs
openssl req -x509 -nodes -days 730 -newkey rsa:2048 \
  -keyout certs/key.pem \
  -out certs/cert.pem \
  -subj "/C=GT/ST=Guatemala/L=Guatemala/O=PolloMayoreo/CN=20.206.200.98"
echo "Certificado generado en ./certs/"
