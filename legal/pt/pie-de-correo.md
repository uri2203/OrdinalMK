# Rodapé legal de e-mail — prospecção B2B (português)

**Versão:** 3.0 · **Última atualização:** 25 de dezembro de 2026 · **Vigência:** a partir da sua publicação

Vai no final de cada e-mail da campanha no Instantly, igual para todos os contatos, para que nunca falte. O OrdinalMK só preenche o assunto e o parágrafo de abertura (que já diz de onde veio o dado).

**Variáveis:**
- `{{origen_dato}}`: variável que o OrdinalMK envia ao Instantly (por exemplo, "o site de vocês" ou "um diretório público").
- `{ENLACE_DE_BAJA}`: o link de descadastramento em um clique que o Instantly insere. A campanha também deve ter ativado o cabeçalho List-Unsubscribe de um clique e "parar ao responder".

## Versão Brasil

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Cidade do México, México [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Esta é uma mensagem comercial. Escrevemos porque o seu e-mail comercial aparece em {{origen_dato}} e o nosso software se relaciona com a sua atividade.
Não quer receber mais e-mails? Clique aqui: {ENLACE_DE_BAJA} ou responda "SAIR". Não voltaremos a escrever.
Aviso de privacidade para contatos comerciais: [[POR COMPLETAR: URL del aviso para prospectos]]
Avaliação de legítimo interesse: [[POR COMPLETAR: URL pública de la evaluación de interés legítimo]]
```

## Portugal

Não usar: a prospecção a frio para Portugal está bloqueada na política por país. Se um dia for habilitada, usar este mesmo texto com "correio eletrónico" em vez de "e-mail" e "anular a subscrição" em vez de "descadastramento", e rever a base legal antes.

## Por que cada linha está aí

| Linha | Quem pede |
|---|---|
| Nome do remetente e marca | Identidade do remetente em todas as leis de e-mail comercial; transparência (LGPD) |
| Endereço postal | CAN-SPAM; identificação do controlador |
| E-mail de contato | Canal para exercer direitos (LGPD art. 18) |
| "Esta é uma mensagem comercial" | Transparência; não enganar sobre a natureza da mensagem |
| Por que recebe e de onde veio o dado | LGPD (transparência, legítimo interesse); RGPD art. 14 (fonte) |
| Descadastramento em um clique e por resposta | Oposição ao legítimo interesse (LGPD); requisitos do Gmail (RFC 8058) e do Instantly |
| Link para o aviso e para a avaliação | LGPD (transparência; avaliação de legítimo interesse documentada, Guia ANPD) |
