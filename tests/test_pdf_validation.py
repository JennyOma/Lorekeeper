
"""Local tests for LoreKeeper's preliminary PDF checks."""

import importlib.util
import os
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch


# Deliberately minimal PDF-like markers, not a complete PDF.
PDF_MARKERS = b"%PDF-1.4\nstartxref\n0\n%%EOF\n"

TEST_BUCKET = "test-bucket"
TEST_KEY = "uploads/test-user/test-document.pdf"
TEST_KMS_KEY = "arn:aws:kms:eu-west-2:111122223333:key/test-key"


class TestPdfValidation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        handler_path = (
            Path(__file__).resolve().parents[1]
            / "backend"
            / "register_upload"
            / "handler.py"
        )

        cls.fake_s3 = MagicMock()
        fake_dynamodb = MagicMock()

        environment = {
            "DOCUMENTS_TABLE": "test-documents",
            "DOCUMENT_BUCKET": TEST_BUCKET,
            "DOCUMENT_KMS_KEY_ARN": TEST_KMS_KEY,
        }

        # Prevent the handler from creating real AWS clients.
        with (
            patch.dict(os.environ, environment),
            patch("boto3.client", return_value=cls.fake_s3),
            patch("boto3.resource", return_value=fake_dynamodb),
        ):
            spec = importlib.util.spec_from_file_location(
                "lorekeeper_pdf_test_handler",
                handler_path,
            )
            cls.handler = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.handler)

    def setUp(self):
        self.fake_s3.reset_mock(
            return_value=True,
            side_effect=True,
        )

    def set_s3_object(
        self,
        content=PDF_MARKERS,
        content_type="application/pdf",
        encryption="aws:kms",
        kms_key=TEST_KMS_KEY,
    ):
        self.fake_s3.get_object.return_value = {
            "ContentLength": len(content),
            "ContentType": content_type,
            "ServerSideEncryption": encryption,
            "SSEKMSKeyId": kms_key,
            "Body": BytesIO(content),
        }

    def run_check(self, size):
        return self.handler.check_pdf(
            TEST_BUCKET,
            TEST_KEY,
            "test-version-1",
            size,
        )

    def test_pdf_markers_pass_basic_checks(self):
        self.set_s3_object()

        result = self.run_check(len(PDF_MARKERS))

        self.assertEqual(result, "BASIC_CHECKS_PASSED")

    def test_plain_text_is_rejected(self):
        fake_file = b"This is not a real PDF."
        self.set_s3_object(content=fake_file)

        result = self.run_check(len(fake_file))

        self.assertEqual(result, "REJECTED")

    def test_oversized_file_is_rejected_without_download(self):
        oversized = self.handler.MAX_FILE_SIZE + 1

        result = self.run_check(oversized)

        self.assertEqual(result, "REJECTED")
        self.fake_s3.get_object.assert_not_called()

    def test_wrong_content_type_is_rejected(self):
        self.set_s3_object(content_type="text/plain")

        result = self.run_check(len(PDF_MARKERS))

        self.assertEqual(result, "REJECTED")

    def test_missing_kms_encryption_is_rejected(self):
        self.set_s3_object(encryption="AES256")

        result = self.run_check(len(PDF_MARKERS))

        self.assertEqual(result, "REJECTED")

    def test_wrong_kms_key_is_rejected(self):
        self.set_s3_object(kms_key="another-key")

        result = self.run_check(len(PDF_MARKERS))

        self.assertEqual(result, "REJECTED")

    def test_missing_pdf_end_marker_is_rejected(self):
        incomplete = b"%PDF-1.4\nstartxref\n0\n"
        self.set_s3_object(content=incomplete)

        result = self.run_check(len(incomplete))

        self.assertEqual(result, "REJECTED")

    def test_exact_s3_object_version_is_requested(self):
        self.set_s3_object()

        self.run_check(len(PDF_MARKERS))

        self.fake_s3.get_object.assert_called_once_with(
            Bucket=TEST_BUCKET,
            Key=TEST_KEY,
            VersionId="test-version-1",
        )


if __name__ == "__main__":
    unittest.main()
