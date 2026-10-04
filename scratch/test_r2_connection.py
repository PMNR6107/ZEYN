import os
import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

account_id = os.getenv("R2_ACCOUNT_ID")
access_key_id = os.getenv("R2_ACCESS_KEY_ID")
secret_access_key = os.getenv("R2_SECRET_ACCESS_KEY")
endpoint_url = os.getenv("R2_ENDPOINT_URL")

print(f"Connecting to Cloudflare R2:")
print(f"  Account ID: {account_id}")
print(f"  Endpoint  : {endpoint_url}")
print(f"  Access Key: {access_key_id[:6]}...{access_key_id[-4:] if access_key_id else ''}")

s3_client = boto3.client(
    service_name="s3",
    endpoint_url=endpoint_url,
    aws_access_key_id=access_key_id,
    aws_secret_access_key=secret_access_key,
    config=Config(signature_version="s3v4"),
    region_name="auto"
)

try:
    response = s3_client.list_buckets()
    buckets = response.get("Buckets", [])
    print(f"\nConnection SUCCESSFUL! Found {len(buckets)} bucket(s):")
    for b in buckets:
        print(f"  - {b['Name']} (Created: {b['CreationDate']})")
except Exception as e:
    print(f"\nConnection Error: {type(e).__name__}: {e}")
