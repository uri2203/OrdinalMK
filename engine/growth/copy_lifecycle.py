"""
OrdinalMK — Crecimiento: textos de los correos de ciclo de vida.

Reglas de estos textos: cortos, honestos, sin cifras inventadas, sin
urgencia falsa, sin testimonios. Las reseñas se PIDEN (buenas o malas), nunca
se escriben. En Yayika nunca se pone ningún dato del ciclo en un correo.

Marcadores: {brand} {trial_days} {recipes_run} {agents} {review_links}
y {link_<nombre>} = config/growth.yaml -> links.<nombre> (si falta, el paso
NO sale y el motor dice qué enlace falta).
"""

# ── Pie obligatorio (todos los correos) ──────────────────────────────────
FOOTER = {
    'es': "—\nRecibes este correo porque confirmaste tu suscripción a {brand}. Darte de baja: {link_unsubscribe}",
    'en': "—\nYou're getting this because you confirmed your subscription to {brand}. Unsubscribe: {link_unsubscribe}",
    'pt': "—\nVocê recebe este e-mail porque confirmou sua inscrição em {brand}. Cancelar inscrição: {link_unsubscribe}",
    'fr': "—\nVous recevez cet e-mail car vous avez confirmé votre inscription à {brand}. Se désinscrire : {link_unsubscribe}",
    'de': "—\nDu erhältst diese E-Mail, weil du dein Abo bei {brand} bestätigt hast. Abmelden: {link_unsubscribe}",
    'it': "—\nRicevi questa email perché hai confermato l'iscrizione a {brand}. Annulla l'iscrizione: {link_unsubscribe}",
    'nl': "—\nJe ontvangt deze e-mail omdat je je inschrijving bij {brand} hebt bevestigd. Uitschrijven: {link_unsubscribe}",
    'zh': "—\n你收到这封邮件，是因为你确认订阅了 {brand}。退订：{link_unsubscribe}",
    'ja': "—\n{brand} の配信登録を確認されたため、このメールをお送りしています。配信停止：{link_unsubscribe}",
    'ko': "—\n{brand} 구독을 확인하셨기 때문에 이 메일을 보내드립니다. 수신 거부: {link_unsubscribe}",
    'ar': "—\nتصلك هذه الرسالة لأنك أكّدت اشتراكك في {brand}. لإلغاء الاشتراك: {link_unsubscribe}",
    'hi': "—\nआपको यह ईमेल इसलिए मिला क्योंकि आपने {brand} की सदस्यता पक्की की थी। सदस्यता छोड़ें: {link_unsubscribe}",
}

# Cuando no sabemos qué agentes usó (TuIAlista)
AGENTS_FALLBACK = {'es': 'tu agente', 'en': 'your agent', 'pt': 'seu agente',
                   'fr': 'votre agent', 'de': 'dein Agent', 'it': 'il tuo agente'}

# ── TuIAlista (es en pt fr de it) ────────────────────────────────────────
TUIALISTA = {
    'welcome': {
        'es': ("Tu prueba de {brand} empezó: corre tu primera receta",
               "Hola. Tienes {trial_days} días para probar {brand}.\n"
               "Lo más rápido para saber si te sirve: abre tu agente y corre tu primera receta. "
               "Guía paso a paso: {link_first_recipe}\n"
               "Tus archivos no salen de tu computadora. La IA en la nube solo si tú la prendes."),
        'en': ("Your {brand} trial has started: run your first recipe",
               "Hi. You have {trial_days} days to try {brand}.\n"
               "The quickest way to know if it helps: open your agent and run your first recipe. "
               "Step-by-step guide: {link_first_recipe}\n"
               "Your files don't leave your computer. Cloud AI only if you turn it on."),
        'pt': ("Seu teste do {brand} começou: rode sua primeira receita",
               "Olá. Você tem {trial_days} dias para testar o {brand}.\n"
               "O jeito mais rápido de saber se serve para você: abra seu agente e rode sua primeira receita. "
               "Guia passo a passo: {link_first_recipe}\n"
               "Seus arquivos não saem do seu computador. IA na nuvem só se você ligar."),
        'fr': ("Votre essai de {brand} a commencé : lancez votre première recette",
               "Bonjour. Vous avez {trial_days} jours pour essayer {brand}.\n"
               "Le plus rapide pour savoir si cela vous aide : ouvrez votre agent et lancez votre première recette. "
               "Guide pas à pas : {link_first_recipe}\n"
               "Vos fichiers ne quittent pas votre ordinateur. L'IA dans le cloud seulement si vous l'activez."),
        'de': ("Dein {brand}-Test läuft: Starte dein erstes Rezept",
               "Hallo. Du hast {trial_days} Tage, um {brand} zu testen.\n"
               "Am schnellsten merkst du, ob es dir hilft: Öffne deinen Agenten und starte dein erstes Rezept. "
               "Schritt-für-Schritt-Anleitung: {link_first_recipe}\n"
               "Deine Dateien verlassen deinen Computer nicht. Cloud-KI nur, wenn du sie einschaltest."),
        'it': ("La tua prova di {brand} è iniziata: avvia la tua prima ricetta",
               "Ciao. Hai {trial_days} giorni per provare {brand}.\n"
               "Il modo più rapido per capire se ti serve: apri il tuo agente e avvia la tua prima ricetta. "
               "Guida passo passo: {link_first_recipe}\n"
               "I tuoi file non escono dal tuo computer. L'IA nel cloud solo se la attivi tu."),
    },
    'activation_nudge': {
        'es': ("¿Te atoraste con tu primera receta?",
               "Todavía no corres tu primera receta en {brand}. Si algo no quedó claro, responde este correo con tu duda.\n"
               "Guía: {link_first_recipe}\n"
               "Si antes quieres ver algo útil sin instalar nada, prueba la herramienta gratuita «Descubre quién te debe»: {link_free_tool}"),
        'en': ("Stuck on your first recipe?",
               "You haven't run your first recipe in {brand} yet. If something wasn't clear, reply to this email with your question.\n"
               "Guide: {link_first_recipe}\n"
               "Want to see something useful without installing anything first? Try the free tool \"Find out who owes you\": {link_free_tool}"),
        'pt': ("Travou na sua primeira receita?",
               "Você ainda não rodou sua primeira receita no {brand}. Se algo não ficou claro, responda este e-mail com sua dúvida.\n"
               "Guia: {link_first_recipe}\n"
               "Quer ver algo útil sem instalar nada antes? Teste a ferramenta grátis \"Descubra quem te deve\": {link_free_tool}"),
        'fr': ("Bloqué sur votre première recette ?",
               "Vous n'avez pas encore lancé votre première recette dans {brand}. Si quelque chose n'est pas clair, répondez à cet e-mail avec votre question.\n"
               "Guide : {link_first_recipe}\n"
               "Envie de voir quelque chose d'utile sans rien installer d'abord ? Essayez l'outil gratuit « Qui vous doit de l'argent » : {link_free_tool}"),
        'de': ("Hängst du beim ersten Rezept fest?",
               "Du hast in {brand} noch kein Rezept gestartet. Wenn etwas unklar war, antworte einfach mit deiner Frage auf diese E-Mail.\n"
               "Anleitung: {link_first_recipe}\n"
               "Willst du erst etwas Nützliches ohne Installation sehen? Probier das kostenlose Tool „Wer schuldet dir Geld?“: {link_free_tool}"),
        'it': ("Bloccato sulla prima ricetta?",
               "Non hai ancora avviato la tua prima ricetta in {brand}. Se qualcosa non è chiaro, rispondi a questa email con la tua domanda.\n"
               "Guida: {link_first_recipe}\n"
               "Vuoi vedere qualcosa di utile senza installare nulla? Prova lo strumento gratuito «Scopri chi ti deve soldi»: {link_free_tool}"),
    },
    'progress': {
        'es': ("Tu avance en {brand}",
               "Esto llevas en tu prueba:\n- Recetas corridas: {recipes_run}\n- Agentes que usaste: {agents}\n"
               "Si quieres seguir usándolos después de la prueba, elige tu licencia aquí (pagas solo los agentes que usas): {link_pricing}"),
        'en': ("Your progress in {brand}",
               "Here's your trial so far:\n- Recipes run: {recipes_run}\n- Agents used: {agents}\n"
               "To keep using them after the trial, pick your license here (you only pay for the agents you use): {link_pricing}"),
        'pt': ("Seu progresso no {brand}",
               "Isto é o que você fez no teste:\n- Receitas rodadas: {recipes_run}\n- Agentes usados: {agents}\n"
               "Para continuar usando depois do teste, escolha sua licença aqui (você paga só os agentes que usa): {link_pricing}"),
        'fr': ("Où vous en êtes avec {brand}",
               "Votre essai jusqu'ici :\n- Recettes lancées : {recipes_run}\n- Agents utilisés : {agents}\n"
               "Pour continuer après l'essai, choisissez votre licence ici (vous ne payez que les agents que vous utilisez) : {link_pricing}"),
        'de': ("Dein Fortschritt mit {brand}",
               "So weit bist du in deinem Test:\n- Gestartete Rezepte: {recipes_run}\n- Genutzte Agenten: {agents}\n"
               "Wenn du sie nach dem Test weiter nutzen willst, wähle hier deine Lizenz (du zahlst nur die Agenten, die du nutzt): {link_pricing}"),
        'it': ("I tuoi progressi con {brand}",
               "Ecco la tua prova finora:\n- Ricette avviate: {recipes_run}\n- Agenti usati: {agents}\n"
               "Per continuare dopo la prova, scegli qui la tua licenza (paghi solo gli agenti che usi): {link_pricing}"),
    },
    'trial_2_days': {
        'es': ("Te quedan 2 días de prueba",
               "Tu prueba de {brand} termina en 2 días. Para seguir después, elige los agentes que quieres conservar: {link_pricing}\n"
               "Puedes cancelar cuando quieras desde tu portal: {link_portal}"),
        'en': ("2 days left in your trial",
               "Your {brand} trial ends in 2 days. To keep going afterwards, choose the agents you want to keep: {link_pricing}\n"
               "You can cancel anytime from your portal: {link_portal}"),
        'pt': ("Faltam 2 dias do seu teste",
               "Seu teste do {brand} termina em 2 dias. Para continuar depois, escolha os agentes que quer manter: {link_pricing}\n"
               "Você pode cancelar quando quiser no seu portal: {link_portal}"),
        'fr': ("Plus que 2 jours d'essai",
               "Votre essai de {brand} se termine dans 2 jours. Pour continuer ensuite, choisissez les agents à garder : {link_pricing}\n"
               "Vous pouvez annuler quand vous voulez depuis votre portail : {link_portal}"),
        'de': ("Noch 2 Tage Testphase",
               "Dein {brand}-Test endet in 2 Tagen. Wenn du danach weitermachen willst, wähle die Agenten, die du behalten möchtest: {link_pricing}\n"
               "Du kannst jederzeit über dein Portal kündigen: {link_portal}"),
        'it': ("Mancano 2 giorni alla fine della prova",
               "La tua prova di {brand} finisce tra 2 giorni. Per continuare dopo, scegli gli agenti che vuoi tenere: {link_pricing}\n"
               "Puoi disdire quando vuoi dal tuo portale: {link_portal}"),
    },
    'trial_1_day': {
        'es': ("Mañana termina tu prueba",
               "Tu prueba de {brand} termina mañana. Si te está sirviendo, aquí eliges tus agentes: {link_pricing}\n"
               "Puedes cancelar cuando quieras desde tu portal: {link_portal}"),
        'en': ("Your trial ends tomorrow",
               "Your {brand} trial ends tomorrow. If it's helping, choose your agents here: {link_pricing}\n"
               "You can cancel anytime from your portal: {link_portal}"),
        'pt': ("Seu teste termina amanhã",
               "Seu teste do {brand} termina amanhã. Se está servindo, escolha seus agentes aqui: {link_pricing}\n"
               "Você pode cancelar quando quiser no seu portal: {link_portal}"),
        'fr': ("Votre essai se termine demain",
               "Votre essai de {brand} se termine demain. S'il vous est utile, choisissez vos agents ici : {link_pricing}\n"
               "Vous pouvez annuler quand vous voulez depuis votre portail : {link_portal}"),
        'de': ("Morgen endet deine Testphase",
               "Dein {brand}-Test endet morgen. Wenn er dir hilft, wähle hier deine Agenten: {link_pricing}\n"
               "Du kannst jederzeit über dein Portal kündigen: {link_portal}"),
        'it': ("Domani finisce la tua prova",
               "La tua prova di {brand} finisce domani. Se ti è utile, scegli qui i tuoi agenti: {link_pricing}\n"
               "Puoi disdire quando vuoi dal tuo portale: {link_portal}"),
    },
    'trial_ended': {
        'es': ("Terminó tu prueba de {brand}",
               "Tu prueba de {trial_days} días terminó. Si quieres seguir, eliges tus agentes aquí: {link_pricing}\n"
               "Si algo no te funcionó, responde este correo y cuéntanos qué fue: nos sirve para mejorar."),
        'en': ("Your {brand} trial has ended",
               "Your {trial_days}-day trial has ended. If you want to keep going, choose your agents here: {link_pricing}\n"
               "If something didn't work for you, reply and tell us what it was: it helps us improve."),
        'pt': ("Seu teste do {brand} terminou",
               "Seu teste de {trial_days} dias terminou. Se quiser continuar, escolha seus agentes aqui: {link_pricing}\n"
               "Se algo não funcionou, responda este e-mail e conte o que foi: isso nos ajuda a melhorar."),
        'fr': ("Votre essai de {brand} est terminé",
               "Votre essai de {trial_days} jours est terminé. Pour continuer, choisissez vos agents ici : {link_pricing}\n"
               "Si quelque chose n'a pas fonctionné, répondez-nous et dites-nous quoi : cela nous aide à nous améliorer."),
        'de': ("Dein {brand}-Test ist vorbei",
               "Deine {trial_days}-tägige Testphase ist vorbei. Wenn du weitermachen willst, wähle hier deine Agenten: {link_pricing}\n"
               "Hat etwas nicht funktioniert? Antworte und sag uns, was es war: Das hilft uns, besser zu werden."),
        'it': ("La tua prova di {brand} è terminata",
               "La tua prova di {trial_days} giorni è terminata. Se vuoi continuare, scegli qui i tuoi agenti: {link_pricing}\n"
               "Se qualcosa non ha funzionato, rispondi e raccontaci cosa: ci aiuta a migliorare."),
    },
    'winback': {
        'es': ("¿Le damos otra oportunidad a {brand}?",
               "Hace un mes cancelaste {brand}. Si tu negocio vuelve a necesitar ayuda con el papeleo, aquí siguen los agentes: {link_pricing}\n"
               "Y si cancelaste por algo que no funcionó, responde este correo y cuéntanos qué fue."),
        'en': ("Give {brand} another try?",
               "You canceled {brand} a month ago. If your business needs help with paperwork again, the agents are here: {link_pricing}\n"
               "And if you canceled because something didn't work, reply and tell us what it was."),
        'pt': ("Que tal dar outra chance ao {brand}?",
               "Faz um mês que você cancelou o {brand}. Se seu negócio voltar a precisar de ajuda com a papelada, os agentes continuam aqui: {link_pricing}\n"
               "E se você cancelou porque algo não funcionou, responda e conte o que foi."),
        'fr': ("Redonner une chance à {brand} ?",
               "Vous avez annulé {brand} il y a un mois. Si votre entreprise a de nouveau besoin d'aide pour la paperasse, les agents sont toujours là : {link_pricing}\n"
               "Et si vous avez annulé parce que quelque chose ne marchait pas, répondez-nous pour nous dire quoi."),
        'de': ("Gibst du {brand} noch eine Chance?",
               "Du hast {brand} vor einem Monat gekündigt. Wenn dein Unternehmen wieder Hilfe beim Papierkram braucht, findest du die Agenten hier: {link_pricing}\n"
               "Und wenn du gekündigt hast, weil etwas nicht funktioniert hat, antworte und sag uns, was es war."),
        'it': ("Diamo un'altra possibilità a {brand}?",
               "Hai disdetto {brand} un mese fa. Se la tua attività ha di nuovo bisogno di aiuto con le pratiche, gli agenti sono qui: {link_pricing}\n"
               "E se hai disdetto perché qualcosa non funzionava, rispondi e raccontaci cosa."),
    },
    'review_request': {
        'es': ("¿Nos dejas una reseña honesta?",
               "Llevas dos semanas con {brand}. Si tienes un minuto, ¿nos dejas una reseña honesta, buena o mala? "
               "Ayuda a que otros negocios decidan con información real.\n{review_links}"),
        'en': ("Would you leave an honest review?",
               "You've been using {brand} for two weeks. If you have a minute, would you leave an honest review, good or bad? "
               "It helps other businesses decide with real information.\n{review_links}"),
        'pt': ("Você deixaria uma avaliação sincera?",
               "Você usa o {brand} há duas semanas. Se tiver um minuto, deixaria uma avaliação sincera, boa ou ruim? "
               "Isso ajuda outros negócios a decidir com informação real.\n{review_links}"),
        'fr': ("Pourriez-vous laisser un avis honnête ?",
               "Vous utilisez {brand} depuis deux semaines. Si vous avez une minute, pourriez-vous laisser un avis honnête, positif ou négatif ? "
               "Cela aide d'autres entreprises à décider avec de vraies informations.\n{review_links}"),
        'de': ("Schreibst du uns eine ehrliche Bewertung?",
               "Du nutzt {brand} seit zwei Wochen. Wenn du eine Minute hast: Schreibst du uns eine ehrliche Bewertung, gut oder schlecht? "
               "Sie hilft anderen Unternehmen, mit echten Informationen zu entscheiden.\n{review_links}"),
        'it': ("Ci lasci una recensione sincera?",
               "Usi {brand} da due settimane. Se hai un minuto, ci lasci una recensione sincera, positiva o negativa? "
               "Aiuta altre attività a decidere con informazioni reali.\n{review_links}"),
    },
}

# ── Last-Mile (12 idiomas) ───────────────────────────────────────────────
LASTMILE = {
    'create_company': {
        'es': ("Bienvenido al piloto de {brand}: crea tu empresa",
               "Gracias por unirte al programa piloto. Primer paso: crea tu empresa en {brand}, con el nombre, logo y colores que verán tus clientes.\n"
               "Guía: {link_help_company}\nEntrar: {link_app}"),
        'en': ("Welcome to the {brand} pilot: set up your company",
               "Thanks for joining the pilot program. First step: set up your company in {brand}, with the name, logo and colors your customers will see.\n"
               "Guide: {link_help_company}\nSign in: {link_app}"),
        'pt': ("Boas-vindas ao piloto da {brand}: crie sua empresa",
               "Obrigado por entrar no programa piloto. Primeiro passo: crie sua empresa na {brand}, com o nome, logo e cores que seus clientes vão ver.\n"
               "Guia: {link_help_company}\nEntrar: {link_app}"),
        'fr': ("Bienvenue dans le pilote {brand} : créez votre entreprise",
               "Merci d'avoir rejoint le programme pilote. Première étape : créez votre entreprise dans {brand}, avec le nom, le logo et les couleurs que verront vos clients.\n"
               "Guide : {link_help_company}\nSe connecter : {link_app}"),
        'de': ("Willkommen im {brand}-Pilotprogramm: Lege dein Unternehmen an",
               "Danke, dass du beim Pilotprogramm dabei bist. Erster Schritt: Lege dein Unternehmen in {brand} an, mit Namen, Logo und Farben, die deine Kunden sehen.\n"
               "Anleitung: {link_help_company}\nAnmelden: {link_app}"),
        'it': ("Benvenuto nel pilota di {brand}: crea la tua azienda",
               "Grazie per esserti unito al programma pilota. Primo passo: crea la tua azienda su {brand}, con nome, logo e colori che vedranno i tuoi clienti.\n"
               "Guida: {link_help_company}\nAccedi: {link_app}"),
        'nl': ("Welkom bij de {brand}-pilot: maak je bedrijf aan",
               "Bedankt dat je meedoet aan het pilotprogramma. Eerste stap: maak je bedrijf aan in {brand}, met de naam, het logo en de kleuren die je klanten zien.\n"
               "Handleiding: {link_help_company}\nInloggen: {link_app}"),
        'zh': ("欢迎加入 {brand} 试点：创建你的公司",
               "感谢加入试点计划。第一步：在 {brand} 中创建你的公司，设置客户将看到的名称、标志和颜色。\n"
               "指南：{link_help_company}\n登录：{link_app}"),
        'ja': ("{brand} パイロットへようこそ：会社を登録しましょう",
               "パイロットプログラムへのご参加ありがとうございます。最初のステップとして、お客様に表示される社名・ロゴ・カラーで {brand} に会社を登録してください。\n"
               "ガイド：{link_help_company}\nログイン：{link_app}"),
        'ko': ("{brand} 파일럿에 오신 것을 환영합니다: 회사를 등록하세요",
               "파일럿 프로그램에 참여해 주셔서 감사합니다. 첫 단계로, 고객에게 보일 이름·로고·색상으로 {brand}에 회사를 등록하세요.\n"
               "가이드: {link_help_company}\n로그인: {link_app}"),
        'ar': ("مرحبًا بك في البرنامج التجريبي لـ {brand}: أنشئ شركتك",
               "شكرًا لانضمامك إلى البرنامج التجريبي. الخطوة الأولى: أنشئ شركتك في {brand} بالاسم والشعار والألوان التي سيراها عملاؤك.\n"
               "الدليل: {link_help_company}\nتسجيل الدخول: {link_app}"),
        'hi': ("{brand} पायलट में आपका स्वागत है: अपनी कंपनी बनाएँ",
               "पायलट प्रोग्राम से जुड़ने के लिए धन्यवाद। पहला कदम: {brand} में अपनी कंपनी बनाएँ, उसी नाम, लोगो और रंगों के साथ जो आपके ग्राहक देखेंगे।\n"
               "गाइड: {link_help_company}\nलॉग इन: {link_app}"),
    },
    'first_driver': {
        'es': ("Da de alta a tu primer repartidor",
               "Con un repartidor dado de alta ya puedes asignarle entregas y ver su ruta en tiempo real.\nGuía: {link_help_driver}"),
        'en': ("Add your first driver",
               "Once a driver is added, you can assign deliveries and see their route in real time.\nGuide: {link_help_driver}"),
        'pt': ("Cadastre seu primeiro entregador",
               "Com um entregador cadastrado, você já pode atribuir entregas e ver a rota em tempo real.\nGuia: {link_help_driver}"),
        'fr': ("Ajoutez votre premier livreur",
               "Une fois un livreur ajouté, vous pouvez lui attribuer des livraisons et suivre son itinéraire en temps réel.\nGuide : {link_help_driver}"),
        'de': ("Lege deinen ersten Fahrer an",
               "Sobald ein Fahrer angelegt ist, kannst du ihm Lieferungen zuweisen und seine Route in Echtzeit sehen.\nAnleitung: {link_help_driver}"),
        'it': ("Aggiungi il tuo primo corriere",
               "Con un corriere registrato puoi assegnargli le consegne e vedere il suo percorso in tempo reale.\nGuida: {link_help_driver}"),
        'nl': ("Voeg je eerste bezorger toe",
               "Zodra een bezorger is toegevoegd, kun je leveringen toewijzen en de route live volgen.\nHandleiding: {link_help_driver}"),
        'zh': ("添加你的第一位配送员",
               "添加配送员后，你就可以给他分配配送任务，并实时查看路线。\n指南：{link_help_driver}"),
        'ja': ("最初の配達員を登録しましょう",
               "配達員を登録すると、配達を割り当ててルートをリアルタイムで確認できます。\nガイド：{link_help_driver}"),
        'ko': ("첫 배송 기사를 등록하세요",
               "배송 기사를 등록하면 배송을 배정하고 경로를 실시간으로 볼 수 있습니다.\n가이드: {link_help_driver}"),
        'ar': ("أضف أول مندوب توصيل",
               "بعد إضافة مندوب، يمكنك إسناد التوصيلات إليه ومتابعة مساره مباشرة.\nالدليل: {link_help_driver}"),
        'hi': ("अपना पहला डिलीवरी एजेंट जोड़ें",
               "डिलीवरी एजेंट जोड़ने के बाद आप उसे डिलीवरी सौंप सकते हैं और उसका रूट रीयल टाइम में देख सकते हैं।\nगाइड: {link_help_driver}"),
    },
    'first_shipment': {
        'es': ("¿Creamos tu primer envío?",
               "Aún no tienes envíos en {brand}. Crea uno de prueba para ver todo el recorrido: asignación, ruta y aviso a tu cliente.\n"
               "Guía: {link_help_shipment}\nSi algo te frena, responde este correo."),
        'en': ("Ready for your first delivery?",
               "You don't have any deliveries in {brand} yet. Create a test one to see the whole flow: assignment, route and customer notification.\n"
               "Guide: {link_help_shipment}\nIf something is holding you back, reply to this email."),
        'pt': ("Vamos criar sua primeira entrega?",
               "Você ainda não tem entregas na {brand}. Crie uma de teste para ver todo o percurso: atribuição, rota e aviso ao cliente.\n"
               "Guia: {link_help_shipment}\nSe algo estiver travando, responda este e-mail."),
        'fr': ("On crée votre première livraison ?",
               "Vous n'avez encore aucune livraison dans {brand}. Créez-en une de test pour voir tout le parcours : attribution, itinéraire et notification au client.\n"
               "Guide : {link_help_shipment}\nSi quelque chose vous bloque, répondez à cet e-mail."),
        'de': ("Legen wir deine erste Lieferung an?",
               "Du hast in {brand} noch keine Lieferungen. Leg eine Testlieferung an und sieh dir den ganzen Ablauf an: Zuweisung, Route und Kundenbenachrichtigung.\n"
               "Anleitung: {link_help_shipment}\nWenn dich etwas aufhält, antworte auf diese E-Mail."),
        'it': ("Creiamo la tua prima consegna?",
               "Non hai ancora consegne su {brand}. Creane una di prova per vedere tutto il percorso: assegnazione, itinerario e avviso al cliente.\n"
               "Guida: {link_help_shipment}\nSe qualcosa ti blocca, rispondi a questa email."),
        'nl': ("Zullen we je eerste levering aanmaken?",
               "Je hebt nog geen leveringen in {brand}. Maak een testlevering aan en bekijk het hele proces: toewijzing, route en melding aan de klant.\n"
               "Handleiding: {link_help_shipment}\nLoop je ergens tegenaan? Beantwoord deze e-mail."),
        'zh': ("来创建你的第一单配送吧",
               "你在 {brand} 中还没有配送单。创建一单测试配送，看看完整流程：分配、路线和客户通知。\n"
               "指南：{link_help_shipment}\n如果遇到问题，直接回复这封邮件。"),
        'ja': ("最初の配送を作成しましょう",
               "{brand} にはまだ配送がありません。テスト配送を1件作成して、割り当て・ルート・お客様への通知までの流れをご確認ください。\n"
               "ガイド：{link_help_shipment}\nお困りのことがあれば、このメールにご返信ください。"),
        'ko': ("첫 배송을 만들어 볼까요?",
               "{brand}에 아직 배송이 없습니다. 테스트 배송을 하나 만들어 배정, 경로, 고객 알림까지 전체 흐름을 확인해 보세요.\n"
               "가이드: {link_help_shipment}\n막히는 부분이 있으면 이 메일에 답장해 주세요."),
        'ar': ("هل ننشئ أول عملية توصيل لك؟",
               "لا توجد لديك عمليات توصيل في {brand} حتى الآن. أنشئ عملية تجريبية لترى المسار كاملًا: الإسناد والمسار وإشعار العميل.\n"
               "الدليل: {link_help_shipment}\nإذا واجهتك أي عقبة، فرد على هذه الرسالة."),
        'hi': ("क्या आपकी पहली डिलीवरी बनाएँ?",
               "{brand} में अभी आपकी कोई डिलीवरी नहीं है। एक टेस्ट डिलीवरी बनाकर पूरा प्रोसेस देखें: असाइनमेंट, रूट और ग्राहक को सूचना।\n"
               "गाइड: {link_help_shipment}\nकहीं अटकें तो इस ईमेल का जवाब दें।"),
    },
    'tracking_page': {
        'es': ("Tus clientes pueden seguir su entrega con tu marca",
               "Cada envío tiene una página de rastreo con el nombre de tu empresa, para que tu cliente vea dónde va su entrega.\nCómo compartirla: {link_help_tracking}"),
        'en': ("Your customers can track deliveries under your brand",
               "Every delivery has a tracking page with your company's name, so your customer can see where their delivery is.\nHow to share it: {link_help_tracking}"),
        'pt': ("Seus clientes acompanham a entrega com a sua marca",
               "Cada entrega tem uma página de rastreamento com o nome da sua empresa, para o cliente ver onde está a entrega.\nComo compartilhar: {link_help_tracking}"),
        'fr': ("Vos clients suivent leur livraison à vos couleurs",
               "Chaque livraison a une page de suivi au nom de votre entreprise, pour que votre client voie où en est sa livraison.\nComment la partager : {link_help_tracking}"),
        'de': ("Deine Kunden verfolgen Lieferungen unter deiner Marke",
               "Jede Lieferung hat eine Tracking-Seite mit dem Namen deines Unternehmens, damit dein Kunde sieht, wo seine Lieferung ist.\nSo teilst du sie: {link_help_tracking}"),
        'it': ("I tuoi clienti seguono la consegna con il tuo marchio",
               "Ogni consegna ha una pagina di tracciamento con il nome della tua azienda, così il cliente vede dove si trova la consegna.\nCome condividerla: {link_help_tracking}"),
        'nl': ("Je klanten volgen hun levering onder jouw merk",
               "Elke levering heeft een trackingpagina met de naam van je bedrijf, zodat je klant ziet waar de levering is.\nZo deel je hem: {link_help_tracking}"),
        'zh': ("你的客户可以在你的品牌下追踪配送",
               "每单配送都有一个带你公司名称的追踪页面，客户可以看到配送进度。\n如何分享：{link_help_tracking}"),
        'ja': ("お客様が御社ブランドで配送状況を確認できます",
               "すべての配送に御社名入りの追跡ページがあり、お客様は荷物の現在地を確認できます。\n共有方法：{link_help_tracking}"),
        'ko': ("고객이 귀사 브랜드로 배송을 추적할 수 있습니다",
               "모든 배송에는 회사 이름이 표시된 추적 페이지가 있어 고객이 배송 위치를 확인할 수 있습니다.\n공유 방법: {link_help_tracking}"),
        'ar': ("يتابع عملاؤك التوصيل باسم علامتك",
               "لكل عملية توصيل صفحة تتبّع تحمل اسم شركتك، ليعرف عميلك أين وصلت شحنته.\nطريقة مشاركتها: {link_help_tracking}"),
        'hi': ("आपके ग्राहक आपके ब्रांड के साथ डिलीवरी ट्रैक कर सकते हैं",
               "हर डिलीवरी का एक ट्रैकिंग पेज होता है जिस पर आपकी कंपनी का नाम होता है, ताकि ग्राहक देख सके कि डिलीवरी कहाँ है।\nशेयर कैसे करें: {link_help_tracking}"),
    },
    'cfdi_mx': {
        'es': ("Factura tus entregas: CFDI 4.0 con Carta Porte",
               "{brand} emite CFDI 4.0 con Carta Porte y cobra por OXXO y SPEI.\nCómo configurarlo: {link_help_cfdi}"),
        'en': ("Invoice your deliveries: CFDI 4.0 with Carta Porte",
               "{brand} issues CFDI 4.0 invoices with Carta Porte and collects payments via OXXO and SPEI.\nHow to set it up: {link_help_cfdi}"),
        'pt': ("Fature suas entregas: CFDI 4.0 com Carta Porte",
               "A {brand} emite CFDI 4.0 com Carta Porte e recebe por OXXO e SPEI.\nComo configurar: {link_help_cfdi}"),
        'fr': ("Facturez vos livraisons : CFDI 4.0 avec Carta Porte",
               "{brand} émet des factures CFDI 4.0 avec Carta Porte et encaisse via OXXO et SPEI.\nComment le configurer : {link_help_cfdi}"),
        'de': ("Rechne deine Lieferungen ab: CFDI 4.0 mit Carta Porte",
               "{brand} stellt CFDI-4.0-Rechnungen mit Carta Porte aus und kassiert über OXXO und SPEI.\nSo richtest du es ein: {link_help_cfdi}"),
        'it': ("Fattura le tue consegne: CFDI 4.0 con Carta Porte",
               "{brand} emette fatture CFDI 4.0 con Carta Porte e incassa tramite OXXO e SPEI.\nCome configurarlo: {link_help_cfdi}"),
        'nl': ("Factureer je leveringen: CFDI 4.0 met Carta Porte",
               "{brand} maakt CFDI 4.0-facturen met Carta Porte en int betalingen via OXXO en SPEI.\nZo stel je het in: {link_help_cfdi}"),
        'zh': ("为配送开票：CFDI 4.0 与 Carta Porte",
               "{brand} 可开具含 Carta Porte 的 CFDI 4.0 发票，并支持通过 OXXO 和 SPEI 收款。\n设置方法：{link_help_cfdi}"),
        'ja': ("配送の請求書発行：CFDI 4.0（Carta Porte 対応）",
               "{brand} は Carta Porte 付きの CFDI 4.0 を発行し、OXXO と SPEI で集金できます。\n設定方法：{link_help_cfdi}"),
        'ko': ("배송 청구서 발행: Carta Porte 포함 CFDI 4.0",
               "{brand}는 Carta Porte가 포함된 CFDI 4.0을 발행하고 OXXO와 SPEI로 수금합니다.\n설정 방법: {link_help_cfdi}"),
        'ar': ("فوتر عمليات التوصيل: CFDI 4.0 مع Carta Porte",
               "يصدر {brand} فواتير CFDI 4.0 مع Carta Porte ويحصّل المدفوعات عبر OXXO وSPEI.\nطريقة الإعداد: {link_help_cfdi}"),
        'hi': ("अपनी डिलीवरी का बिल बनाएँ: Carta Porte के साथ CFDI 4.0",
               "{brand} Carta Porte के साथ CFDI 4.0 इनवॉइस जारी करता है और OXXO व SPEI से भुगतान लेता है।\nसेटअप कैसे करें: {link_help_cfdi}"),
    },
    'review_request': {
        'es': ("¿Nos dejas una reseña honesta de {brand}?",
               "Llevas un mes con {brand}. Si tienes un minuto, ¿nos dejas una reseña honesta, buena o mala? Ayuda a otras empresas de reparto a decidir con información real.\n{review_links}"),
        'en': ("Would you leave an honest review of {brand}?",
               "You've been using {brand} for a month. If you have a minute, would you leave an honest review, good or bad? It helps other delivery companies decide with real information.\n{review_links}"),
        'pt': ("Você deixaria uma avaliação sincera da {brand}?",
               "Você usa a {brand} há um mês. Se tiver um minuto, deixaria uma avaliação sincera, boa ou ruim? Isso ajuda outras empresas de entrega a decidir com informação real.\n{review_links}"),
        'fr': ("Un avis honnête sur {brand} ?",
               "Vous utilisez {brand} depuis un mois. Si vous avez une minute, pourriez-vous laisser un avis honnête, positif ou négatif ? Cela aide d'autres entreprises de livraison à décider avec de vraies informations.\n{review_links}"),
        'de': ("Eine ehrliche Bewertung für {brand}?",
               "Du nutzt {brand} seit einem Monat. Wenn du eine Minute hast: Schreibst du eine ehrliche Bewertung, gut oder schlecht? Sie hilft anderen Lieferunternehmen, mit echten Informationen zu entscheiden.\n{review_links}"),
        'it': ("Una recensione sincera su {brand}?",
               "Usi {brand} da un mese. Se hai un minuto, ci lasci una recensione sincera, positiva o negativa? Aiuta altre aziende di consegne a decidere con informazioni reali.\n{review_links}"),
        'nl': ("Laat je een eerlijke review achter voor {brand}?",
               "Je gebruikt {brand} nu een maand. Heb je een minuut? Laat dan een eerlijke review achter, goed of slecht. Dat helpt andere bezorgbedrijven kiezen op basis van echte informatie.\n{review_links}"),
        'zh': ("能为 {brand} 写一条真实评价吗？",
               "你使用 {brand} 已经一个月了。如果有一分钟时间，能留下一条真实评价吗？好评差评都可以。这能帮助其他配送公司根据真实信息做决定。\n{review_links}"),
        'ja': ("{brand} の率直なレビューをお願いできますか",
               "{brand} をご利用いただいて1か月になります。もしお時間があれば、良い点も悪い点も率直なレビューをお寄せください。他の配送会社が実際の情報で判断する助けになります。\n{review_links}"),
        'ko': ("{brand}에 솔직한 리뷰를 남겨 주시겠어요?",
               "{brand}를 사용하신 지 한 달이 되었습니다. 잠시 시간이 되신다면 좋든 나쁘든 솔직한 리뷰를 남겨 주세요. 다른 배송 회사들이 실제 정보로 결정하는 데 도움이 됩니다.\n{review_links}"),
        'ar': ("هل تترك تقييمًا صادقًا لـ {brand}؟",
               "مضى شهر على استخدامك {brand}. إن كان لديك دقيقة، فهل تترك تقييمًا صادقًا، إيجابيًا كان أو سلبيًا؟ يساعد ذلك شركات توصيل أخرى على القرار بمعلومات حقيقية.\n{review_links}"),
        'hi': ("क्या आप {brand} की ईमानदार समीक्षा लिखेंगे?",
               "आपको {brand} इस्तेमाल करते हुए एक महीना हो गया है। अगर एक मिनट हो, तो अच्छी या बुरी, एक ईमानदार समीक्षा लिखेंगे? इससे दूसरी डिलीवरी कंपनियों को असली जानकारी से फ़ैसला लेने में मदद मिलती है।\n{review_links}"),
    },
}

# ── Yayika (es en pt fr de) ──────────────────────────────────────────────
YAYIKA = {
    'founder_welcome': {
        'es': ("Bienvenida a las fundadoras de {brand}",
               "Gracias por ser fundadora de {brand}. Para empezar, descubre en qué fase de tu ciclo estás con la calculadora: {link_calculator}\n"
               "Tus datos de ciclo son tuyos."),
        'en': ("Welcome to the {brand} founders",
               "Thank you for being a {brand} founder. To get started, find out which phase of your cycle you're in with the calculator: {link_calculator}\n"
               "Your cycle data is yours."),
        'pt': ("Boas-vindas às fundadoras do {brand}",
               "Obrigada por ser fundadora do {brand}. Para começar, descubra em que fase do ciclo você está com a calculadora: {link_calculator}\n"
               "Seus dados de ciclo são seus."),
        'fr': ("Bienvenue parmi les fondatrices de {brand}",
               "Merci d'être fondatrice de {brand}. Pour commencer, découvrez dans quelle phase de votre cycle vous êtes grâce au calculateur : {link_calculator}\n"
               "Vos données de cycle vous appartiennent."),
        'de': ("Willkommen bei den {brand}-Gründerinnen",
               "Danke, dass du {brand}-Gründerin bist. Finde zum Start mit dem Rechner heraus, in welcher Zyklusphase du gerade bist: {link_calculator}\n"
               "Deine Zyklusdaten gehören dir."),
    },
    'log_cycle': {
        'es': ("Registra tu ciclo para armar tu plan",
               "Con tu ciclo registrado, {brand} te sugiere qué acomodar en cada fase de tu semana. Regístralo aquí: {link_app}"),
        'en': ("Log your cycle to build your plan",
               "Once your cycle is logged, {brand} suggests what to schedule in each phase of your week. Log it here: {link_app}"),
        'pt': ("Registre seu ciclo para montar seu plano",
               "Com seu ciclo registrado, o {brand} sugere o que encaixar em cada fase da sua semana. Registre aqui: {link_app}"),
        'fr': ("Enregistrez votre cycle pour construire votre plan",
               "Une fois votre cycle enregistré, {brand} vous suggère quoi placer dans chaque phase de votre semaine. Enregistrez-le ici : {link_app}"),
        'de': ("Trag deinen Zyklus ein und bau deinen Plan",
               "Sobald dein Zyklus eingetragen ist, schlägt dir {brand} vor, was du in welche Phase deiner Woche legst. Hier eintragen: {link_app}"),
    },
    'phase_plan': {
        'es': ("Tu semana por fases",
               "Abre tu plan por fases en la app para ver qué tareas acomodar esta semana: {link_app}\n"
               "Por privacidad, en los correos nunca ponemos datos de tu ciclo."),
        'en': ("Your week, phase by phase",
               "Open your phase plan in the app to see which tasks to schedule this week: {link_app}\n"
               "For privacy, we never put your cycle data in emails."),
        'pt': ("Sua semana por fases",
               "Abra seu plano por fases no app para ver quais tarefas encaixar nesta semana: {link_app}\n"
               "Por privacidade, nunca colocamos dados do seu ciclo nos e-mails."),
        'fr': ("Votre semaine, phase par phase",
               "Ouvrez votre plan par phases dans l'appli pour voir quelles tâches placer cette semaine : {link_app}\n"
               "Par respect de votre vie privée, nous ne mettons jamais vos données de cycle dans les e-mails."),
        'de': ("Deine Woche nach Phasen",
               "Öffne deinen Phasenplan in der App und sieh, welche Aufgaben du diese Woche wohin legst: {link_app}\n"
               "Aus Datenschutzgründen stehen deine Zyklusdaten nie in E-Mails."),
    },
    'founder_review': {
        'es': ("¿Cómo te ha ido con {brand}? (respuesta honesta)",
               "Como fundadora, tu opinión decide qué mejoramos. ¿Nos cuentas con honestidad qué te sirve y qué no? Solo responde este correo.\n"
               "Si además quieres que publiquemos tu opinión como reseña, dínoslo: la usamos tal cual la escribas, con tu nombre o solo tus iniciales."),
        'en': ("How's {brand} going for you? (honest answer)",
               "As a founder, your opinion decides what we improve. Would you tell us honestly what works for you and what doesn't? Just reply to this email.\n"
               "If you'd also like us to publish your opinion as a review, tell us: we'll use it exactly as you write it, with your name or just your initials."),
        'pt': ("Como está sendo o {brand} para você? (resposta sincera)",
               "Como fundadora, sua opinião decide o que melhoramos. Conta para a gente, com sinceridade, o que funciona e o que não funciona? É só responder este e-mail.\n"
               "Se também quiser que publiquemos sua opinião como avaliação, avise: usamos do jeito que você escrever, com seu nome ou só suas iniciais."),
        'fr': ("Comment ça se passe avec {brand} ? (réponse honnête)",
               "En tant que fondatrice, votre avis décide de ce que nous améliorons. Pouvez-vous nous dire honnêtement ce qui vous sert et ce qui ne vous sert pas ? Il suffit de répondre à cet e-mail.\n"
               "Si vous voulez aussi que nous publiions votre avis, dites-le-nous : nous l'utiliserons tel que vous l'écrivez, avec votre nom ou seulement vos initiales."),
        'de': ("Wie läuft es mit {brand}? (ehrliche Antwort)",
               "Als Gründerin entscheidet deine Meinung, was wir verbessern. Sagst du uns ehrlich, was dir hilft und was nicht? Antworte einfach auf diese E-Mail.\n"
               "Wenn wir deine Meinung auch als Bewertung veröffentlichen sollen, sag es uns: Wir nutzen sie genau so, wie du sie schreibst, mit deinem Namen oder nur deinen Initialen."),
    },
    'winback': {
        'es': ("¿Volvemos a planear tu mes juntas?",
               "Hace un mes cancelaste tu membresía de {brand}. Si quieres retomar, los planes siguen desde $179 MXN al mes: {link_plans}\n"
               "Y si cancelaste por algo que no te funcionó, responde este correo y cuéntanos."),
        'en': ("Plan your month with us again?",
               "You canceled your {brand} membership a month ago. If you'd like to come back, plans still start at MX$179 a month: {link_plans}\n"
               "And if you canceled because something didn't work for you, reply and tell us."),
        'pt': ("Vamos voltar a planejar seu mês juntas?",
               "Faz um mês que você cancelou sua assinatura do {brand}. Se quiser voltar, os planos continuam a partir de MX$179 por mês: {link_plans}\n"
               "E se cancelou porque algo não funcionou, responda e conte para a gente."),
        'fr': ("On planifie à nouveau votre mois ensemble ?",
               "Vous avez annulé votre abonnement {brand} il y a un mois. Si vous voulez revenir, les formules commencent toujours à 179 MXN par mois : {link_plans}\n"
               "Et si vous avez annulé parce que quelque chose ne vous convenait pas, répondez-nous pour nous le dire."),
        'de': ("Planen wir deinen Monat wieder gemeinsam?",
               "Du hast deine {brand}-Mitgliedschaft vor einem Monat gekündigt. Wenn du zurückkommen möchtest: Die Pläne starten weiterhin ab 179 MXN im Monat: {link_plans}\n"
               "Und wenn du gekündigt hast, weil etwas nicht gepasst hat, antworte und erzähl es uns."),
    },
}

COPY = {'tuialista': TUIALISTA, 'lastmile': LASTMILE, 'yayika': YAYIKA}
