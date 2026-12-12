import json
from datetime import datetime, timezone

def lambda_handler(event, context):
    body = {}
    if event.get("body"):
        try:
            body = json.loads(event["body"])
        except Exception:
            body = {"raw": event["body"]}

    target = body.get("target", "health-check")
    version = body.get("version", "v1")

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({
            "status": "SUCCESS",
            "message": f"Hybrid Cloud deployment recorded for {target}",
            "target_cloud": target,
            "build_version": version,
            "timestamp_utc": datetime.now(timezone.utc).isoformat()
        })
    }