import ssl, socket
from datetime import datetime

def check_cert(hostname):
    ctx = ssl.create_default_context()
    conn = ctx.wrap_socket(socket.socket(), server_hostname=hostname)
    conn.connect((hostname, 443))
    cert = conn.getpeercert()
    expiry = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
    days_left = (expiry - datetime.utcnow()).days
    issuer = dict(x[0] for x in cert['issuer'])
    print(f"=== {hostname} ===")
    print(f"Issuer: {issuer.get('organizationName', 'Unknown')}")
    print(f"Expires: {cert['notAfter']}")
    print(f"Days Left: {days_left}")
    print()
    conn.close()

check_cert("github.com")
check_cert("sis.kalasalingam.ac.in")
