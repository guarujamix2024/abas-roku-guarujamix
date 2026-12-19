# ☀️ Rádio GuarujaMix — telas automáticas do canal Roku

Este repositório é o **robô das abas** do canal Roku da Rádio GuarujaMix
(Guarujá, SP). A cada 30 minutos ele lê as fontes oficiais, desenha as
telinhas com o solzinho da rádio e publica sempre nos **mesmos endereços
fixos**. Assim, ninguém precisa renovar imagem na mão.

## As 4 telas (1280×720)

| Arquivo | Aba no Roku | Fonte dos dados |
|---|---|---|
| `clima.jpg` | Clima do Guarujá | [Open-Meteo](https://open-meteo.com) — Weather data by Open-Meteo.com (CC BY 4.0) |
| `balsas.jpg` | Balsas Ferry Boat Vicente de Carvalho e Bertioga | [AcquaVias](https://horamarcada.acquavias.com.br) — tempos de espera das travessias |
| `transito.jpg` | Trânsito Anchieta/Imigrantes/Bertioga | [Painel CCM da ARTESP](https://ccm.artesp.sp.gov.br/rodovias/trafego) / Ecovias |
| `praias.jpg` | Condições das praias do Guarujá | [CETESB](https://sistemasinter.cetesb.sp.gov.br/praias/qualipraias-web.html) — boletim semanal de balneabilidade |

Cada imagem leva impressos a **data/hora da atualização** e o **crédito da
fonte**. Se uma fonte falhar numa rodada, o robô **mantém a última imagem
boa** (com a hora antiga visível) — ele nunca inventa número.

## Como funciona

- `gerar_telas.py` — o gerador das 4 telas (Python + Pillow).
- `.github/workflows/atualizar-telas.yml` — o agendamento no GitHub
  Actions (a cada 30 min) que gera e publica no GitHub Pages.
- `public/` — as imagens publicadas nos endereços fixos.

Tudo gratuito em repositório público, **sem nenhuma senha, chave ou dado
pessoal** neste repositório. Os dados mostrados são factuais e públicos,
sempre com crédito à fonte e telefone oficial quando existe
(AcquaVias 0800 080 0038 • Ecovias 0800 019 7878).

## Rodar na mão (teste)

```bash
pip install Pillow pypdf
python gerar_telas.py            # as 4 telas
python gerar_telas.py clima      # só uma
```
