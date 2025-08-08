import asyncio
import aiodns
from urllib.parse import urlparse
import ipaddress

INPUT_FILE = "urls.txt"      # входной файл
OUTPUT_FILE = "output.txt"      # куда писать результат
DNS_SERVER = "77.88.8.8"          # DNS-сервер для запросов

# --- Чтение и парсинг входных данных ---
def extract_domain(line: str) -> str:
    line = line.strip()
    line_list = line.split("/")
    if not line:
        return None
    if len(line_list) > 1:
        # Это URL — достанем хост
        return line_list[0]
    else:
        # Уже домен
        return line

def load_domains(filename: str):
    domains = []
    with open(filename, "r", encoding="utf-8") as f:
        for line in f:
            domain = extract_domain(line)
            if domain:
                domains.append(domain)
    return list(set(domains))  # убираем дубликаты

# --- Проверка на приватный IP ---
def is_private_ip(ip: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip)
        return ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local
    except ValueError:
        return False

# --- Асинхронное разрешение DNS ---
async def resolve_domain(domain: str, resolver: aiodns.DNSResolver) -> tuple:
    try:
        result = await resolver.gethostbyname(domain, socket.AF_INET)
        if result and result.addresses:
            ip = result.addresses[0]
            return domain, ip
    except Exception:
        return domain, None

async def main():
    domains = load_domains(INPUT_FILE)
    resolver = aiodns.DNSResolver(nameservers=[DNS_SERVER])

    tasks = [resolve_domain(domain, resolver) for domain in domains]
    results = await asyncio.gather(*tasks)

    public_ips = []
    private_ips = []

    for domain, ip in results:
        if ip:
            if is_private_ip(ip):
                private_ips.append(f"{domain}:{ip}")
            else:
                public_ips.append(f"{domain}:{ip}")
        else:
            public_ips.append(f"{domain}:ERROR")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("=== PUBLIC IPs ===\n")
        f.write("\n".join(public_ips))
        f.write("\n\n=== PRIVATE IPs ===\n")
        f.write("\n".join(private_ips))

if __name__ == "__main__":
    import socket
    asyncio.run(main())