"""Diagnose the S3/Railway bucket settings. Run inside the deployed service:
    railway ssh
    python check_storage.py
Prints which variables are set (never the secret values) and tests list / put / head / delete.
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.conf import settings as s

if not getattr(s, "USE_S3", False):
    sys.exit("USE_S3 is False: no BUCKET / AWS_STORAGE_BUCKET_NAME variable is set on this service.")

mask = lambda v: (v[:4] + "..." + v[-2:] + f" (len {len(v)})") if v else "MISSING"
print("bucket        :", s.AWS_STORAGE_BUCKET_NAME)
print("endpoint      :", s.AWS_S3_ENDPOINT_URL)
print("region        :", s.AWS_S3_REGION_NAME)
print("addressing    :", s.AWS_S3_ADDRESSING_STYLE)
print("access key id :", mask(s.AWS_ACCESS_KEY_ID))
print("secret key    :", "set" if s.AWS_SECRET_ACCESS_KEY else "MISSING", f"(len {len(s.AWS_SECRET_ACCESS_KEY or '')})")
print("old AWS_* vars still in the environment:",
      [k for k in ("AWS_STORAGE_BUCKET_NAME", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_S3_ENDPOINT_URL",
                   "AWS_S3_REGION_NAME", "AWS_S3_CUSTOM_DOMAIN") if os.environ.get(k)] or "none")
print()

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

client = boto3.client(
    "s3",
    endpoint_url=s.AWS_S3_ENDPOINT_URL,
    region_name=s.AWS_S3_REGION_NAME,
    aws_access_key_id=s.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=s.AWS_SECRET_ACCESS_KEY,
    config=Config(signature_version="s3v4", s3={"addressing_style": s.AWS_S3_ADDRESSING_STYLE}),
)
B, KEY = s.AWS_STORAGE_BUCKET_NAME, "covers/_check.txt"


def step(name, fn):
    try:
        fn()
        print(f"OK    {name}")
    except ClientError as e:
        print(f"FAIL  {name}: {e.response['Error'].get('Code')} - {e.response['Error'].get('Message')}")
    except Exception as e:
        print(f"FAIL  {name}: {type(e).__name__}: {e}")


step("list objects", lambda: client.list_objects_v2(Bucket=B, MaxKeys=1))
step("put object", lambda: client.put_object(Bucket=B, Key=KEY, Body=b"hello"))
step("head object", lambda: client.head_object(Bucket=B, Key=KEY))
step("delete object", lambda: client.delete_object(Bucket=B, Key=KEY))
