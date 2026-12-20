# Terraform — AWS Infrastructure

Provisions a production-grade footprint for the platform:

- **VPC** (3 AZs, public + private subnets, NAT)
- **EKS** cluster for workloads
- **MSK** (managed Kafka) for `market.ticks` and `trading.signals`
- **ElastiCache (Redis)** for inference caching
- **ECR** repositories for the four service images

> **Cost warning:** This stack is NOT free-tier. MSK + EKS + 3 NAT gateways will
> burn ~$8–15/day minimum. Run `terraform destroy` when finished.

## Usage

```bash
cd terraform
terraform init
terraform plan  -var="aws_region=us-east-1" -var="project=tip"
terraform apply -var="aws_region=us-east-1" -var="project=tip"
# ... deploy workloads ...
terraform destroy -var="aws_region=us-east-1" -var="project=tip"
```

After `apply`, fetch kubeconfig:

```bash
aws eks update-kubeconfig --region us-east-1 --name tip-eks
kubectl apply -f ../k8s/
```
