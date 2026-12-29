import subprocess, collections
c = collections.Counter(); odd = []
print(subprocess.run(["/usr/bin/openssl", "version"], capture_output=True, text=True).stdout)
for _ in range(3000):
    d = subprocess.run(["/usr/bin/openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-outform", "DER"], capture_output=True).stdout
    k = (len(d), d[6] if len(d) > 6 else None); c[k] += 1
    if k != (121, 32): odd.append(d[:12].hex())
print(c, odd[:5])
