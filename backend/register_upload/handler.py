
import os
import uuid
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError


dynamodb = boto3.resource("dynamodb")

TABLE_NAME = os.environ["DOCUMENTS_TABLE"]
EXPECTED_BUCKET = os.environ["DOCUMENT_BUCKET"]

table = dynamodb.Table(TABLE_NAME)


def lambda_handler(event, context):
    registered = 0

    for record in event.get("Records", []):

        # Only handle completed S3 object creation events
        if not record.get("eventName", "").startswith("ObjectCreated:"):
            continue

        bucket = record["s3"]["bucket"]["name"]

        if bucket != EXPECTED_BUCKET:
            continue

        object_info = record["s3"]["object"]
        object_key = unquote_plus(object_info["key"])

        # Expected path:
        # uploads/<CognitoUserID>/<DocumentID>.pdf
        parts = object_key.split("/")

        if len(parts) != 3 or parts[0] != "uploads":
            continue

        user_id = parts[1]
        filename = parts[2]

        if not filename.endswith(".pdf"):
            continue

        # Confirm the identifiers have the expected UUID format
        try:
            uuid.UUID(user_id)
            uuid.UUID(filename[:-4])
        except ValueError:
            continue

        if int(object_info.get("size", 0)) <= 0:
            continue

        item = {
            "UserID": user_id,
            "DocumentID": filename,
            "S3Key": object_key,
            "UploadedAt": record.get(
                "eventTime",
                datetime.now(timezone.utc).isoformat()
            ),
            "ProcessingStatus": "PENDING_VALIDATION",
            "SizeBytes": int(object_info["size"])
        }

        if "versionId" in object_info:
            item["S3VersionID"] = object_info["versionId"]

        try:
            table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(UserID)"
            )
            registered += 1

        except ClientError as error:
            if error.response["Error"]["Code"] == (
                "ConditionalCheckFailedException"
            ):
                # Duplicate S3 notification: do not overwrite.
                continue

            raise

    # Log only a count, not document details
    print(f"Registered documents: {registered}")

    return {"registered": registered}
