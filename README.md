# Equipment Loan Tracker (Container-Based Cloud API)

**Author:** Calvin (`24/532894/TK/59025`)  
**Track:** Track B - Containers (Amazon EC2 + Docker + Amazon ECR + Persistent EBS Volume)  
**Environment:** Personal AWS account (free plan), us-east-1. The course Learner Lab denied ec2:RunInstances, so it could not be used.

## 1. Overview & Use Case
Campus laboratory equipment (sensors, microcontroller boards, cables, and tools) is often lent informally without centralized tracking. This project provides a containerized REST API deployed on AWS that records equipment loans, lists active and returned loans, updates loan statuses, and deletes records while persisting data across container restarts.

## 2. Final (As-Built) Architecture

![Architecture](docs/architecturefinal.drawio.png)

### Architecture Design & Trade-Offs
- **Why Track B (Containers on EC2 + ECR):** Packaging the Flask + Gunicorn service inside a Docker image guarantees identical runtime behavior locally and in the cloud without dependency drift.
- **Data Persistence Trade-Off:** Instead of keeping records in volatile container memory (which resets on crash/restart) or provisioning a separate managed RDS database (higher cost and setup overhead), SQLite is stored on a host-mounted EBS directory (`/home/ec2-user/loan-data:/data`) with `--restart unless-stopped`. This provides ACID persistence at zero additional database cost.
- **Security Posture:** No AWS Access Keys or Secret Keys are stored in code, Docker images, or Git. The EC2 instance authenticates to ECR via an attached IAM Instance Profile (`AmazonEC2ContainerRegistryReadOnly`), and inbound traffic is restricted at the Security Group level.
- **Known Limitations / Trade-Offs:** HTTP only (no TLS), no API authentication, SQLite on a single instance (not horizontally scalable). Data survives container restarts and instance reboots but not instance termination, because the root EBS volume is deleted with the instance. Mitigation for production: separate EBS volume with snapshots, or RDS, plus an ALB with HTTPS.

## 3. AWS Services Used
| Service | Purpose |
| :--- | :--- |
| **Amazon ECR** | Private container registry storing the `loan-tracker:v1` Docker image with AES-256 encryption. |
| **Amazon EC2 (`t3.micro`)** | Virtual server running Amazon Linux 2023 and Docker Engine in the default VPC public subnet. |
| **Amazon EBS** | Root block storage persisting `/home/ec2-user/loan-data/loans.db` across container restarts. |
| **AWS IAM (Instance Profile)** | Grants EC2 least-privilege pull access to Amazon ECR without hardcoded credentials. |
| **Amazon VPC & Security Group** | Network isolation allowing inbound HTTP (port 80) for API traffic and SSH (port 22) restricted to the administrator IP only. |

## 4. Data Entity (`Loan`)
| Field | Type | Description |
| :--- | :--- | :--- |
| `loanId` | String (UUID) | Primary key generated automatically on creation |
| `equipmentName` | String | Name of the borrowed lab item |
| `borrowerName` | String | Name of the student/borrower |
| `loanDate` | String | Borrow date (`YYYY-MM-DD`) |
| `dueDate` | String | Expected return date (`YYYY-MM-DD`) |
| `status` | String | Allowed values: `borrowed` or `returned` |

## 5. API Endpoints
| Method | Endpoint | Description | Success | Error |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Service health check and stored record count | `200 OK` | - |
| `POST` | `/loans` | Create a new equipment loan from JSON body | `201 Created` | `400 Bad Request` |
| `GET` | `/loans` | List all recorded equipment loans | `200 OK` | - |
| `GET` | `/loans/{id}` | Retrieve a single loan by `loanId` | `200 OK` | `404 Not Found` |
| `PUT` | `/loans/{id}` | Update loan fields or mark status `returned` | `200 OK` | `400` / `404` |
| `DELETE` | `/loans/{id}` | Delete a loan record by `loanId` | `200 OK` | `404 Not Found` |

## 6. Step-by-Step Deployment Instructions

### A. Build & Push Image to Amazon ECR (Local PC)
1. Create a private ECR repository named `loan-tracker` in `us-east-1`.
2. Authenticate Docker to ECR, build, tag, and push:
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
docker build -t loan-tracker:v1 .
docker tag loan-tracker:v1 <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/loan-tracker:v1
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/loan-tracker:v1
```

### B. Launch EC2 & Run Container (AWS Cloud)
1. Create an IAM Role for **EC2** attaching `AmazonEC2ContainerRegistryReadOnly`.
2. Launch an **Amazon Linux 2023 (`t3.micro`)** EC2 instance in the default VPC public subnet with Auto-assign Public IP enabled, the IAM role attached, and a Security Group allowing inbound **HTTP (80)** from anywhere and **SSH (22)** from My IP only.
3. Connect via SSH or EC2 Instance Connect and install Docker:
```bash
sudo dnf update -y && sudo dnf install -y docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
```
4. Pull and run the container with persistent volume mapping and automatic restart policy:
```bash
mkdir -p /home/ec2-user/loan-data
aws ecr get-login-password --region us-east-1 | sudo docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
sudo docker run -d --name loan-tracker --restart unless-stopped -p 80:80 -v /home/ec2-user/loan-data:/data <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/loan-tracker:v1
```

## 7. Testing & Verification Scenarios
- **Functionality:** Execute `POST /loans`, `GET /loans`, `PUT /loans/{id}`, `DELETE /loans/{id}`, and invalid payload (`400`) / missing ID (`404`) requests.
- **Data Persistence:** Create a loan via `POST /loans`, restart the container (`sudo docker restart loan-tracker`), and query `GET /loans` to confirm the record persists in `/home/ec2-user/loan-data/loans.db`.
- **Security:** Verify `git log` / repository files contain zero AWS credentials, EC2 uses an IAM instance profile, and unauthorized ports (e.g., port 8080/5000) are blocked by the Security Group.
- **Failure & Recovery:** Force-kill the running container (`sudo docker kill loan-tracker`), confirm Docker automatically restarts it within seconds (`sudo docker ps`), and verify `GET /health` and `GET /loans` return intact data.

## 8. Cleanup Instructions (Stop Billing)
After capturing screenshots and recording the demo video:
1. Stop and remove the Docker container on EC2 (`sudo docker rm -f loan-tracker`).
2. In **EC2 Console**, select the instance -> **Instance state** -> **Terminate instance**.
3. In **Amazon ECR Console**, select the `loan-tracker` repository -> **Delete** (including stored images).

## 9. Testing Evidence & Learner Lab Execution Note

- **Amazon ECR Deployment:** Built and pushed `loan-tracker:v1` to private Amazon ECR (`891377289867.dkr.ecr.us-east-1.amazonaws.com/loan-tracker`) in AWS Academy Learner Lab.
- **IAM Policy Restriction:** Attempted EC2 provisioning (`us-east-1`), which created Security Group rules but returned `AccessDenied` on `ec2:CreateKeyPair` and `ec2:RunInstances` under the course `voclabs` IAM role.
- **Runtime Verification:** Verified CRUD (`201`/`200`), input validation (`400`/`404`), SQLite volume persistence (`docker restart` retaining `/data/loans.db`), security (`AKIA` scan + blocked port `8080`), and automatic crash recovery (`SIGKILL` auto-restart) on `loan-tracker:v1`.

### Screenshots
![Amazon ECR](evidence/01-amazon-ecr.png)
![EC2 IAM Restriction](evidence/02-ec2-iam-denied.png)
![CRUD Create and Read](evidence/03-crud-create-read.png)
![Input Validation](evidence/04-input-validation.png)
![CRUD Update and Delete](evidence/05-crud-update-delete.png)
![Data Persistence](evidence/06-data-persistence.png)
![Security Verification](evidence/07-security-verification.png)
![Crash Recovery](evidence/08-crash-recovery.png)
