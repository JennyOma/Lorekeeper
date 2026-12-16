# \# LoreKeeper — Your Legal Document Companion

#

# \*\*A privacy-first, serverless legal-document assistant built with AWS, Terraform and Python.\*\*

#

# \*\*Project status:\*\* Active development | Working secure upload and metadata-registration prototype

#

# \## Overview

#

# LoreKeeper is a personal cloud engineering project exploring how people can securely store, understand and eventually redact sensitive legal documents.

#

# The initial use case focuses on fictional family-court documents from England and Wales. The long-term goal is to help users understand procedural directions, identify sensitive information and prepare reviewed, redacted copies for appropriate sharing.

#

# The project also demonstrates infrastructure as code, serverless computing, authentication, access control and event-driven architecture.

#

# \## What I've built

#

# \- \*\*Private document storage:\*\* Amazon S3 with versioning, Block Public Access and KMS encryption.

# \- \*\*User authentication:\*\* Amazon Cognito user pool and application client.

# \- \*\*Protected API:\*\* Amazon API Gateway with JWT authentication, upload-specific OAuth scope and throttling.

# \- \*\*Upload service:\*\* Python AWS Lambda function generating short-lived, user-specific S3 upload authorisations.

# \- \*\*Automatic document registration:\*\* S3 event notifications invoke a second Lambda function when a PDF is uploaded.

# \- \*\*Document metadata:\*\* Amazon DynamoDB stores user and document identifiers, S3 object references and processing status.

# \- \*\*Operational logging:\*\* Amazon CloudWatch Logs.

# \- \*\*Infrastructure as code:\*\* Terraform manages the AWS resources.

# \- \*\*Development security:\*\* GitHub Actions checks, Gitleaks scanning and Git rules excluding credentials, Terraform state and generated files.

#

# \## Current architecture

#

# \*\*Upload flow\*\*

#

# Cognito → API Gateway → Upload Lambda → Amazon S3

#

# \*\*Document registration flow\*\*

#

# Amazon S3 → S3 ObjectCreated event → Registration Lambda → DynamoDB

#

# PDFs are stored in S3. DynamoDB maintains metadata rather than storing the full documents.

#

# New metadata records are marked `PENDING\_VALIDATION` until document-content security checks are implemented.

#

# \## Tests completed

#

# \- Unauthenticated API requests rejected with HTTP 401.

# \- Authenticated requests without the required upload permission rejected with HTTP 403.

# \- Authorised requests successfully obtained upload permission.

# \- A fictional PDF successfully uploaded to Amazon S3.

# \- Uploaded document content verified in S3.

# \- Private bucket access controls checked.

# \- S3 events successfully triggered automatic DynamoDB metadata registration.

#

# \## Technology stack

#

# \*\*Cloud:\*\* Amazon S3, AWS KMS, Lambda, API Gateway, Cognito, DynamoDB, CloudWatch and IAM.

#

# \*\*Development:\*\* Python, Terraform, PowerShell, Git and GitHub Actions.

#

# \## Roadmap

#

# \- Server-side PDF validation and additional upload safeguards.

# \- Secure document retrieval with per-user ownership checks.

# \- Amazon Textract for document text extraction.

# \- Sensitive-information detection using Amazon Comprehend and custom rules.

# \- User-reviewed redaction and permanently sanitised PDF exports.

# \- Amazon Bedrock for grounded document explanations with source citations.

# \- Recoverable Trash, verified deletion and disaster-recovery controls.

# \- CloudTrail, AWS Config, EventBridge and SNS security monitoring.

# \- Accessible web interface with user-friendly messages.

#

# \## Security and project limitations

#

# LoreKeeper is an educational development prototype, \*\*not a production-ready legal-document platform\*\*.

#

# Testing uses synthetic or fictional documents only. Full document validation, malware protection, individual document retrieval authorisation, secure redaction and AI document understanding are not yet implemented.

#

# The application does not provide legal advice. Real sensitive court documents must not be processed until appropriate technical, privacy, legal and operational safeguards have been independently assessed.

#

# \## Project purpose

#

# LoreKeeper is a flagship portfolio project demonstrating practical development in AWS architecture, infrastructure as code, cloud security, Python and serverless event processing.

#

# The longer-term research focus is evaluating privacy-preserving AI document processing and human-reviewed sensitive-information redaction.
- **Basic PDF intake validation:** An event-driven AWS Lambda checks uploaded file size, content type, encryption metadata and preliminary PDF markers. DynamoDB records the result as `BASIC_CHECKS_PASSED` or `REJECTED`. Full structural validation and malware scanning remain planned.
Automated unit tests for preliminary PDF validation, using mocked AWS responses without requiring live uploads.