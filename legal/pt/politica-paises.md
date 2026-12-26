# Política de prospecção por país — e-mail comercial B2B

**Versão:** 3.0 · **Última atualização:** 25 de dezembro de 2026 · **Vigência:** a partir da sua publicação

Esta política diz para quais países se pode escrever a frio (sem consentimento prévio), com quais condições e onde não. O código de envio (`engine/prospecting/compliance.py`, tabela `COUNTRY_RULES`) deve aplicá-la. **Regra de fundo: um país que não esteja na tabela como permitido não é contatado.** É informação para operar, não aconselhamento jurídico; revisão por advogado pendente.

## 1. Regras para todos os países permitidos

1. Só e-mails comerciais do domínio da empresa; nunca e-mails pessoais (gmail, hotmail etc.).
2. Mensagem relacionada à atividade profissional do destinatário.
3. Remetente verdadeiro, assunto não enganoso, identificar que é comercial.
4. Rodapé legal completo (ver `pie-de-correo`): identidade, endereço postal, por que recebe, descadastramento em um clique e por resposta, link para o aviso.
5. Cabeçalhos `List-Unsubscribe` e `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
6. Descadastramento efetivo de imediato e na lista de supressão em no máximo 48 horas (cumpre Gmail 48 h, Austrália 5 dias úteis, EUA e Canadá 10 dias úteis). Link ativo por pelo menos 60 dias.
7. Lista de supressão permanente, comum a todas as marcas, consultada ao salvar e ao enviar.
8. Não escrever se a página diz que não quer publicidade.
9. Prova de origem guardada (fonte, data, texto, hash).
10. Máximo de [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] mensagens por contato; para ao responder.
11. Sem rastreamento de aberturas por pixel nem de cliques em links [[CONFIRMAR: por defecto desactivado en todas las campañas; alternativa: activarlo solo en EE. UU.]].
12. Exclusão automática do contato sem resposta após [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]].

## 2. Tabela por país

Estados: **Permitido** · **Com condições** · **Não permitido** (não se envia e-mail a frio; essas empresas chegam por buscadores, anúncios, diretórios ou cadastro voluntário).

| País | Estado (código hoje) | Condições que o código deve aplicar | Base |
|---|---|---|---|
| **México** | Com condições | Caixa geral (contacto@, info@) ou empresa confirmada; aviso de privacidade no link; oposição em cada e-mail; endereço postal; dados da PROFECO no rodapé; dizer de onde veio o dado; se o destinatário for pessoa física, conferir contra o REPEP da PROFECO antes de enviar. | LFPDPPP 2025; LFPC arts. 16, 17, 18, 18 Bis, 76 Bis VI |
| **Estados Unidos** | Permitido | Cabeçalhos verdadeiros; assunto não enganoso; identificar como anúncio; endereço postal válido; descadastramento em ≤10 dias úteis (aplicamos imediato); link ativo ≥30 dias; não vender nem repassar a lista de descadastramentos. | CAN-SPAM (FTC); multa de até USD 53.088 por e-mail |
| **Canadá** | Com condições | Só endereços publicados pela própria empresa, sem aviso de "não publicidade", com mensagem relacionada à função do destinatário; guardar prova datada (URL + texto); proibido usar endereços comprados ou deduzidos por padrão; identificação e descadastramento; link ≥60 dias; descadastramento ≤10 dias úteis. **Quebec:** enviar em francês. | CASL (CRTC); Carta da língua francesa |
| **França** | Com condições | Mensagem relacionada à profissão; aviso do art. 14 RGPD no primeiro e-mail (fonte do dado); descadastramento em um clique; lista de oposição; contatar dentro do mês seguinte à obtenção do dado ou apagá-lo; representante na UE designado antes de prospectar com regularidade. As caixas genéricas (info@, contact@) de pessoas jurídicas têm menos requisitos segundo a CNIL, mas as regras se aplicam igualmente. | CNIL; RGPD arts. 14, 21, 27 |
| **Brasil** | Com condições | Avaliação de legítimo interesse publicada (`sender.lia_url`); transparência (aviso); canal fácil de oposição e eliminação; sem dados sensíveis. | LGPD art. 7; Guia ANPD de legítimo interesse (fev-2024) |
| **Alemanha** | Não permitido | Proibido sem consentimento prévio expresso, também entre empresas. | UWG §7(2) Nr. 2 |
| **Áustria** | Não permitido | Proibido sem consentimento prévio, também para empresas. | TKG 2021 §174 |
| **Espanha** | Não permitido | Proibido sem solicitação ou autorização expressa prévia; a lei não distingue empresas. | LSSI art. 21 (fonte secundária; BOE não verificado) |
| **Itália** | Não permitido | Consentimento prévio, inclusive para pessoas jurídicas; o endereço ser público não autoriza. | Codice privacy art. 130; Garante (não verificado) |
| **Países Baixos** | Não permitido | Consentimento prévio para consumidores e empresas. | Telecommunicatiewet art. 11.7 |
| **Suíça** | Não permitido | Publicidade em massa por e-mail exige consentimento prévio; não distingue B2B. | UWG suíça art. 3 |
| **Bélgica** | Não permitido | Só seria viável para endereços genéricos de pessoas jurídicas (info@); não para nominativos. Mantém-se bloqueada [[CONFIRMAR: mantener Bélgica bloqueada; alternativa: abrir solo a buzones genéricos de empresas]]. | CDE art. XII.13; RD 4-abr-2003 |
| **Portugal** | Não permitido | Regime de oposição (opt-out) para pessoas coletivas com lista de oposição (não verificado); nominativos = consentimento. Bloqueado até verificar. | Lei 41/2004 (não verificado) |
| **Reino Unido** | Não permitido | Seria viável só para sociedades ("corporate subscribers") e não para autônomos nem algumas sociedades; e-mails nominativos com legítimo interesse. Bloqueado [[CONFIRMAR: mantener Reino Unido bloqueado; alternativa: abrir solo a sociedades con buzón genérico]]. | PECR; UK GDPR (ICO) |
| **Irlanda, Luxemburgo e resto da UE/EEE** | Não permitido | Não revisado em detalhe; consentimento prévio como regra do art. 13 ePrivacy. | Diretiva 2002/58/CE art. 13 |
| **Peru** | Não permitido (não está na tabela) | Se for habilitado: **um único e-mail** pedindo permissão; sem resposta afirmativa, não voltar a escrever (sequência de 1 passo); descadastramento gratuito atendido em 10 dias. | Regulamento da Lei 29733 (DS 016-2024-JUS) art. 26; Código do Consumidor art. 58.1(e) |
| **Colômbia** | Não permitido (não está na tabela) | Se for habilitado: enviar só **de segunda a sexta 7h–19h e sábados 8h–15h, horário de Bogotá; nunca domingos nem feriados**; descadastramento simples; para pessoas naturais, autorização prévia. | Lei 2300 de 2023; Lei 1581 de 2012 |
| **Equador** | Não permitido (não está na tabela) | Se for habilitado: só dias úteis 8h–20h (horário do Equador); não insistir após o descadastramento. | Lei Orgânica de Defesa do Consumidor art. 55 |
| **Argentina, Chile, Uruguai, Rep. Dominicana e resto da América Latina** | Não permitido (não está na tabela) | Se for habilitado: retirada ou bloqueio imediato a pedido; revisar a lei local antes. | Lei 25.326 art. 27 (AR); Lei 18.331 art. 21 (UY); Lei 172-13 art. 71 (DO) |
| **Austrália** | Não permitido | Consentimento expresso ou inferido; proibido usar listas obtidas com software de coleta. | Spam Act 2003 (ACMA) |
| **Nova Zelândia** | Não permitido | Não revisado em detalhe; tratado como consentimento prévio. | — |
| **África do Sul** | Não permitido | Só um único pedido de consentimento (Formulário 4); silêncio não é consentimento. | POPIA s.69 |
| **Japão, Coreia, Índia, Singapura, China, países do Golfo e resto do mundo** | Não permitido | Regimes de consentimento prévio ou não revisados. | — |

**Nota para Portugal:** a prospecção a frio para Portugal está bloqueada. Os termos deste texto (pt-BR) valem igualmente em Portugal: "e-mail" = "correio eletrónico"; "descadastramento" = "anular a subscrição"; "contatar" = "contactar".

## 3. O que o código faz hoje e o que falta

- Hoje `COUNTRY_RULES` permite MX, US, CA, FR e BR; bloqueia DE, AT, ES, IT, PT e GB; qualquer outro país fica bloqueado por padrão. A configuração do projeto só pede MX. [[CONFIRMAR: países habilitados MX, US, CA, FR y BR; alternativa: solo MX al encender]]
- Pendente no código (ver correções): horário por país na campanha, sequência de um único passo para países como o Peru, francês para o Quebec, conferência do REPEP, exclusão por prazo e exclusão UE em 30 dias, registro das respostas "SAIR"/"BAJA" na supressão.

## 4. Como acrescentar um país

1. Revisar a sua lei de e-mail comercial e de dados.
2. Escrever a linha nesta política (estado, condições, base).
3. Acrescentá-lo a `COUNTRY_RULES` com as suas condições, e o seu idioma e oferta em `messages.py` e `projects.yaml`.
4. Criar a sua campanha no Instantly com horário e rodapé no seu idioma.
5. Atualizar o aviso para prospects (base legal e direitos desse país).
