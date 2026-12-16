
import os
import uuid
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError


s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

TABLE_NAME = os.environ["DOCUMENTS_TABLE"]
EXPECTED_BUCKET = os.environ["DOCUMENT_BUCKET"]
EXPECTED_KMS_KEY = os.environ["DOCUMENT_KMS_KEY_ARN"]

MAX_FILE_SIZE = 5 * 1024 * 1024

table = dynamodb.Table(TABLE_NAME)


def check_pdf(bucket, key, version_id, expected_size):
    """Basic file checks only. This is not a malware scan."""

    if not 1 <= expected_size <= MAX_FILE_SIZE:
        return "REJECTED"

    request = {
        "Bucket": bucket,
        "Key": key
    }

    # Inspect the exact version that triggered the event.
    if version_id:
        request["VersionId"] = version_id

    response = s3.get_object(**request)

    try:
        if response["ContentLength"] != expected_size:
            return "REJECTED"

        if response.get("ContentType") != "application/pdf":
            return "REJECTED"

        if response.get("ServerSideEncryption") != "aws:kms":
            return "REJECTED"

        if response.get("SSEKMSKeyId") != EXPECTED_KMS_KEY:
            return "REJECTED"

        # Bound memory usage: never read more than our limit.
        content = response["Body"].read(MAX_FILE_SIZE + 1)

        if len(content) != expected_size:
            return "REJECTED"

        # Check for typical PDF structure markers.
        if not content.startswith(b"%PDF-"):
            return "REJECTED"

        tail = content[-2048:]

        if b"startxref" not in tail or b"%%EOF" not in tail:
            return "REJECTED"

        return "BASIC_CHECKS_PASSED"

    finally:
        response["Body"].close()


def lambda_handler(event, context):
    checked = 0

    for record in event.get("Records", []):
        if not record.get("eventName", "").startswith("ObjectCreated:"):
            continue

        bucket = record["s3"]["bucket"]["name"]

        if bucket != EXPECTED_BUCKET:
            continue

        object_info = record["s3"]["object"]
        object_key = unquote_plus(object_info["key"])
        parts = object_key.split("/")

        if len(parts) != 3 or parts[0] != "uploads":
            continue

        user_id = parts[1]
        filename = parts[2]

        if not filename.endswith(".pdf"):
            continue

        try:
            uuid.UUID(user_id)
            uuid.UUID(filename[:-4])
        except ValueError:
            continue

        version_id = object_info.get("versionId")
        expected_size = int(object_info.get("size", 0))

        item = {
            "UserID": user_id,
            "DocumentID": filename,
            "S3Key": object_key,
            "UploadedAt": record.get(
                "eventTime",
                datetime.now(timezone.utc).isoformat()
            ),
            "ProcessingStatus": "PENDING_VALIDATION",
            "SizeBytes": expected_size
        }

        if version_id:
            item["S3VersionID"] = version_id

        try:
            table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(UserID)"
            )
        except ClientError as error:
            if error.response["Error"]["Code"] != (
                "ConditionalCheckFailedException"
            ):
                raise

            # An existing record may still be pending after
            # a previous interrupted Lambda invocation.

        status = check_pdf(
            bucket,
            object_key,
            version_id,
            expected_size
        )

        values = {
            ":pending": "PENDING_VALIDATION",
            ":status": status,
            ":checked": datetime.now(timezone.utc).isoformat()
        }

        condition = "ProcessingStatus = :pending"

        if version_id:
            condition += " AND S3VersionID = :version"
            values[":version"] = version_id
        else:
            condition += " AND attribute_not_exists(S3VersionID)"

        try:
            table.update_item(
                Key={
                    "UserID": user_id,
                    "DocumentID": filename
                },
                UpdateExpression=(
                    "SET ProcessingStatus = :status, "
                    "CheckedAt = :checked"
                ),
                ConditionExpression=condition,
                ExpressionAttributeValues=values
            )
            checked += 1

        except ClientError as error:
            if error.response["Error"]["Code"] == (
                "ConditionalCheckFailedException"
            ):
                continue
            raise

    # Avoid logging document names, contents or user identities.
    print(f"Documents checked: {checked}")

    return {"checked": checked}
