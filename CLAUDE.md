# Instruções

As instruções deste repositório (para pessoas e IAs) estão em AGENTS.md:

@AGENTS.md

Os padrões da família (iguais em todos os apps) estão em PADROES.md, que não carrega sozinho. Antes de mexer, use a
skill do assunto, que diz qual seção ler: `padroes-tela` (telas, botões, campos, listas, textos, relatórios),
`padroes-ia` (IA, Conversa, CorrerIA, o que um app grava para outro) e, ao terminar, `fechar-versao`. O que mudou em
cada versão está no HISTORICO.md (consulte com grep).

Para gastar menos tokens:
- Procure antes de ler (`grep -n`) e leia só o trecho (offset e limit, ou `sed -n 'A,Bp'`). Um hook barra a leitura
  inteira do PADROES.md, do HISTORICO.md, do CHANGELOG.md, do DOCS.md e dos arquivos gerados pelo build.
- Os gerados (a tela montada, a prévia, o vendor) ficam fora das buscas pelo `.ignore`: leia e mude a fonte.
- Testes: só o fim da saída (`tests/run.sh 2>&1 | tail -n 60`); se falhou, procure as falhas, não leia tudo.
- Leitura larga (vários arquivos ou outro app): um subagente por vez, num modelo menor, que devolve só a conclusão.
