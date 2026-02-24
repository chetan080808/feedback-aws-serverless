import json
import os
import uuid
from datetime import datetime

import boto3
from boto3.dynamodb.conditions import Key, Attr

dynamodb = boto3.resource("dynamodb")
table_name = os.environ.get("TABLE_NAME", "Feedback")
table = dynamodb.Table(table_name)


def lambda_handler(event, context):
    """
    Handles:
    - POST /feedback  -> create feedback item
    - GET  /feedback  -> list feedback items
    """

    http_method = event.get("httpMethod", "")
    path = event.get("path", "")

    # Enable CORS for browser calls (optional but good for demo)
    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }

    # Handle CORS preflight
    if http_method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps({"message": "OK"}),
        }

    # POST /feedback -> create new feedback
    if http_method == "POST" and path.endswith("/feedback"):
        try:
            body = json.loads(event.get("body") or "{}")
        except json.JSONDecodeError:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({"error": "Invalid JSON body"}),
            }

        user_email = body.get("userEmail")
        rating = body.get("rating")
        comments = body.get("comments", "")

        # Basic validation
        if not user_email or rating is None:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps(
                    {"error": "userEmail and rating are required fields"}
                ),
            }

        # Generate metadata
        feedback_id = f"fb-{uuid.uuid4().hex[:8]}"
        created_at = datetime.utcnow().isoformat() + "Z"

        # Try to capture IP address (depends on API Gateway config)
        ip_address = None
        if "requestContext" in event and "identity" in event["requestContext"]:
            ip_address = event["requestContext"]["identity"].get("sourceIp")

        item = {
            "feedbackId": feedback_id,
            "userEmail": user_email,
            "rating": int(rating),
            "comments": comments,
            "createdAt": created_at,
        }

        if ip_address:
            item["ipAddress"] = ip_address

        # Put item into DynamoDB
        table.put_item(Item=item)

        return {
            "statusCode": 201,
            "headers": headers,
            "body": json.dumps(
                {
                    "message": "Feedback submitted successfully",
                    "feedbackId": feedback_id,
                }
            ),
        }

    # GET /feedback -> list feedback items
    if http_method == "GET" and path.endswith("/feedback"):
        # Simple table scan (OK for demo, not for large production tables)
        resp = table.scan()
        items = resp.get("Items", [])

        # Optionally sort by createdAt descending
        items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)

        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps(items),
        }

    # Fallback for unsupported routes
    return {
        "statusCode": 404,
        "headers": headers,
        "body": json.dumps({"error": "Not found"}),
    }
