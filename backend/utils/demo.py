import os
import time
import requests
filePath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "0.dcm")
baseUrl = "http://localhost:8000"
def testApi():
  print("Testing Backend API Flow...")
  import uuid
  email = f"{uuid.uuid4().hex[:6]}@example.com"
  password = "password"
  fullName = "VAK"
  print(f"Registering User {email}...")
  regRes = requests.post(f"{baseUrl}/auth/register", json={
    "email": email,
    "password": password,
    "fullName": fullName
  })
  if regRes.status_code == 409:
    print("User Already Exists! Logging In...")
    logRes = requests.post(f"{baseUrl}/auth/login", json={
      "email": email,
      "password": password
    })
    logRes.raise_for_status()
    token = logRes.json()["accessToken"]
  else:
    regRes.raise_for_status()
    token = regRes.json()["accessToken"]
  print("Got JWT Token!")
  headers = {
    "Authorization": f"Bearer {token}"
  }
  print(f"Uploading File {filePath}...")
  with open(filePath, "rb") as f:
    files = {"file": ("0.dcm", f, "application/dicom")}
    data = {
      "patientAge": 50,
      "patientGender": "male",
      "smokingHistory": True,
      "smokingYears": 20,
      "familyHistory": False
    }
    res = requests.post(f"{baseUrl}/scan/upload", headers=headers, files=files, data=data)
    res.raise_for_status()
  uploadData = res.json()
  scanId = uploadData["scanId"]
  print(f"Upload Successful! Scan ID: {scanId}")
  print("Polling For Status...")
  while True:
    statusRes = requests.get(f"{baseUrl}/scan/{scanId}/status", headers=headers)
    statusRes.raise_for_status()
    statusData = statusRes.json()
    status = statusData["status"]
    print(f"Current Status: {status}")
    if status in ("done", "failed"):
      if status == "failed":
        print(f"Error Message: {statusData.get('errorMessage')}")
      break
    time.sleep(5)
  if status == "done":
    print("Fetching Results...")
    resReq = requests.get(f"{baseUrl}/scan/{scanId}/result", headers=headers)
    resReq.raise_for_status()
    print("Scan Results:")
    import json
    print(json.dumps(resReq.json(), indent=2))
if __name__ == "__main__":
  try:
    testApi()
  except Exception as e:
    print(f"Test Failed With Exception: {e}")