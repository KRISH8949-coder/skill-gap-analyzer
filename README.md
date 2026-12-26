# Skill Gap Analyzer
React + FastAPI + spaCy + Sentence Transformers + PostgreSQL.

    React (S3) <- CloudFront -> /api/* -> FastAPI (EC2) -> RDS PostgreSQL

## 1. Install
Python 3.11, Node.js LTS, Git, VS Code.

## 2. Run locally (uses SQLite, no database setup)
Terminal 1:

    cd backend
    python -m venv .venv
    .venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn main:app --reload

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Commit and push to a new GitHub repo.

## 3. AWS (use one region, e.g. ap-south-1)
First create a budget alert in AWS Billing.

1. EC2: Ubuntu 24.04, t3.small, 20 GB disk. Allow SSH (22) from your IP only. Allow port 8000 from the
   managed prefix list `com.amazonaws.global.cloudfront.origin-facing` (it counts as many rules).
2. RDS: PostgreSQL, smallest instance, public access OFF, initial database name `skillgap`.
   Its security group allows 5432 only from the EC2 security group.
3. On EC2:

       sudo apt update && sudo apt install -y docker.io git
       git clone YOUR_REPO_URL app && cd app/backend
       sudo docker build -t skillgap .
       sudo docker run -d --restart always -p 8000:8000 \
         -e DATABASE_URL='postgresql://USER:PASSWORD@RDS_ENDPOINT:5432/skillgap?sslmode=require' skillgap
       curl localhost:8000/api/health

4. On your PC: `cd frontend && npm run build`. Create a private S3 bucket and upload the CONTENTS of `dist`.
5. CloudFront: create a distribution with the S3 bucket as origin (Origin Access Control),
   default root object `index.html`.
6. Add a second origin: the EC2 public DNS name, HTTP only, port 8000.
7. Add behavior `/api/*` to that origin: all HTTP methods, cache policy CachingDisabled,
   origin request policy AllViewerExceptHostHeader, redirect HTTP to HTTPS.
8. Open the CloudFront URL and test.

If the EC2 instance is stopped and started, its DNS name changes (attach an Elastic IP to avoid this).
Delete or stop EC2, RDS and Elastic IPs when not needed. All of these can cost money.
