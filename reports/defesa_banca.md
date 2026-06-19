# Defesa — perguntas prováveis da banca

Respostas curtas para as perguntas mais esperadas. Os números vêm de
`reports/model_metrics.json` e `reports/clustering_metrics.json`.

**Por que usar clustering?**
Para olhar a estrutura dos dados antes de classificar: ver se as ocorrências
formam grupos por região e horário. Aqui o clustering é exploratório — serve
para levantar hipóteses, não para provar que existem grupos bem definidos.

**O que o silhouette de 0,32 significa?**
Que os grupos se sobrepõem bastante; a separação é fraca. Um valor assim diz
"dá para agrupar, mas as fronteiras não são nítidas". É por isso que tratamos o
clustering como hipótese e não como resultado fechado.

**O clustering provou alguma coisa?**
Não prova. O que ele sugere é que a região central se divide em grupos que
diferem principalmente pelo horário (mesmo centróide espacial, horas médias
diferentes). Isso é coerente com a ideia de que o tempo carrega informação, mas
é indício, não prova.

**Por que o top-3 é alto mesmo no baseline?**
Porque a base é muito desbalanceada. As três naturezas mais frequentes cobrem
~81% das ocorrências, então um modelo que só repete as classes comuns já acerta
~0,81 no top-3. O nosso modelo faz 0,827 — quase igual. Por isso o top-3 não é
um bom critério aqui.

**Então qual é o ganho real do modelo?**
O top-1: 0,457 contra 0,362 do baseline de prioris, cerca de +9,5 pontos
percentuais. É onde latitude, longitude e hora fazem diferença mensurável.

**O modelo é útil mesmo com macro-F1 baixo?**
Para o objetivo proposto (ordenar 2 opções de menu por local e horário), sim,
de forma limitada. Para identificar crimes raros, não — o macro-F1 baixo (0,065)
deixa isso explícito. Não vendemos o modelo como classificador geral.

**Por que não usar o tipo de crime como entrada?**
Porque o tipo de crime é justamente o que queremos prever. Usá-lo como variável
seria vazamento de dado: o modelo "acertaria" copiando a resposta.

**Por que hora_sin e hora_cos em vez da hora direta?**
Porque a hora é cíclica: 23h e 0h são vizinhas, mas como números (23 e 0) ficam
distantes. Seno e cosseno colocam as horas num círculo, então o modelo enxerga
23h e 0h como próximas.

**Os mapas indicam risco real?**
Não. Mapa de calor mostra concentração de registros e de circulação. A Paulista
acende por ser área de muito movimento, não por ser a mais perigosa para um
morador. São coisas diferentes.

**Isso poderia ir para produção / ser usado pela polícia?**
Não na forma atual. É protótipo acadêmico. Ordena opções de menu e sempre deixa
"falar com atendente". Não decide despacho nem policiamento. Para qualquer uso
real faltaria validação temporal, auditoria de viés e governança dos dados.

**Quais seriam os próximos passos?**
Variáveis de contexto (uso do solo, transporte), tratamento do desbalanceamento
e validação temporal (treinar no passado, testar no futuro).

**Qual é a principal contribuição do trabalho?**
Mostrar, com dados, que olhar só a localização concentra a leitura nas áreas de
circulação e que o horário acrescenta informação — pouca, mas mensurável (o
ganho no top-1). E deixar claro onde o método não ajuda: crimes raros e
separação de grupos.
