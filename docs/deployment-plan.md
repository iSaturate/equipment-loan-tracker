# Deployment plan (as built)

1. Build the image from the repo root: docker build -t loan-tracker:v1 .
2. Create private ECR repository loan-tracker (ap-southeast-2) and push the image.
3. Create an IAM role for EC2 with AmazonEC2ContainerRegistryReadOnly.
4. Launch one t3.micro Amazon Linux 2023 instance with that role; security group: HTTP 80 from anywhere, SSH 22 from My IP only.
5. Install Docker, log in to ECR using the instance role, and run: docker run -d --name loan-tracker --restart unless-stopped -p 80:80 -v /home/ec2-user/loan-data:/data <image>
6. Test with scripts/test_api.sh http://<public-ip>, then run persistence, failure/recovery and security tests (see README section 7).
7. Cleanup: terminate the EC2 instance, delete the ECR repository, IAM role and any access keys.
