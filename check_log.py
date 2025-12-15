with open("verification_log.txt", "r", encoding="utf-8", errors="ignore") as f:
    content = f.read()

print("Checking log for success messages...")
if "Recovered SIDs" in content:
    print("SUCCESS: Found 'Recovered SIDs' message.")
else:
    print("FAILURE: 'Recovered SIDs' message not found.")

if "Usando DataFrame de plan de vuelo proporcionado" in content:
    print("SUCCESS: Found 'Usando DataFrame provided' message.")
else:
    print("FAILURE: 'Usando DataFrame provided' message not found.")
