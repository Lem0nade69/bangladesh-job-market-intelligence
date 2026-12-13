from pathlib import Path

p = Path("data/processed/jobs_public.csv")
data = p.read_bytes()

positions = [i for i, byte in enumerate(data) if byte == 0x8D]

print("Total 0x8D bytes:", len(positions))

for i in positions[:10]:
    print("\nOffset:", i)
    print("Context:", repr(data[max(0, i-60):i+60]))

try:
    data.decode("utf-8")
    print("\nUTF-8 validation: Valid")
except UnicodeDecodeError as error:
    print("\nUTF-8 validation:", error)
