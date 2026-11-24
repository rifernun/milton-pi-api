# Infraestrutura como código (Terraform)

| Pasta | Quando usar |
|---|---|
| `academy/` | **AWS Academy Cloud Developing 2.x - Sandbox** (ambiente efêmero, sem ECS, sem criar papéis IAM). RDS + EC2 que roda a pipeline uma vez e se desliga. |

Rode o Terraform de dentro da pasta.
Não commite `terraform.tfstate*` nem `terraform.tfvars` (os `.gitignore` das pastas já cobrem isso).
