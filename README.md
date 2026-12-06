# Mercado Livre MarginGuard & BuyBox Floor Optimizer (MERCADOLIVRE)

Automates real-time net margin calculation by subtracting dynamic Mercado Envios freight, tax brackets (Simples/Lucro Presumido), and platform fees to enforce a hard BuyBox repricing floor. Prevents 'hidden loss' sales by automatically pausing listings that fall below a 12% net contribution margin threshold.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadolivre/mercado-livre-marginguard-buybox-floor-optim
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadolivre/mercado-livre-marginguard-buybox-floor-optim/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadolivre/mercado-livre-marginguard-buybox-floor-optim`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercado-livre-marginguard-buybox-floor-optim/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
