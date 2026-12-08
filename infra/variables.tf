variable "region" {
  type    = string
  default = "ap-southeast-2"
}

variable "profile" {
  type    = string
  default = "inference-payments-gateway-deployer"
}

variable "name" {
  type    = string
  default = "ipg"
}

variable "kubernetes_version" {
  type    = string
  default = "1.35"
}
