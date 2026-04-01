🐱 GatIA: O Assistente de IA de Próxima Geração para Engenharia de Software no Terminal

  O GatIA (Gato + IA) é um projeto de engenharia de software focado em criar um agente autônomo
  e interativo que opera dentro do seu ambiente de desenvolvimento local (CLI). Ele foi
  concebido para ser uma evolução dos assistentes de IA genéricos (como o ChatGPT ou o Gemini
  Web), transformando-os em uma ferramenta de desenvolvimento nativa do sistema operacional,
  com contexto profundo do projeto.

  🚀 Arquitetura e Tecnologia

   - Motor de IA Multimodal: Integrado nativamente com a API google-genai, o GatIA utiliza o
     Gemini 3.0 Flash Preview para processamento de linguagem natural e raciocínio técnico. A
     arquitetura do sistema foi projetada para ser agnóstica a modelos, permitindo trocas
     dinâmicas entre as versões 1.5, 2.0, 2.5 e 3.0 para otimizar latência e custos.
   - Orquestração de Ferramentas (Function Calling): Ao contrário de assistentes que apenas
     "falam", o GatIA possui capacidades executivas reais. Ele utiliza um sistema de Function
     Calling avançado para invocar ferramentas de leitura e edição de arquivos (FileReadTool e
     FileEditTool) diretamente no sistema de arquivos local, permitindo que o agente analise
     código-fonte e aplique refatorações de forma autônoma.
   - Segurança Interativa (Human-in-the-Loop): O GatIA implementa um protocolo de segurança
     rigoroso. Operações sensíveis (como escrita/edição de arquivos) são interceptadas por um
     Callback de Permissão Interativa. O sistema pausa a execução, apresenta uma prévia das
     alterações em um painel estilizado e aguarda a autorização explícita do usuário (Y/n)
     antes de qualquer persistência em disco.

  🎨 Interface e Experiência do Usuário (UX)

   - Estética Dracula High-Contrast: A interface foi inteiramente construída sobre a biblioteca
     rich, adotando a paleta de cores do tema Dracula (Purple, Pink, Green, Yellow). Isso
     garante uma experiência visual de alto nível, reduzindo a fadiga ocular e separando
     claramente o contexto do sistema, o pensamento da IA e a entrada do usuário.
   - Dashboard de Uso e Custos: Implementamos um rastreamento granulado de tokens. O sistema
     calcula o custo estimado de cada turno da conversa em USD e mantém um saldo de sessão
     visível, permitindo que o desenvolvedor tenha controle total sobre seus gastos com APIs de
     nuvem. 
   - Mascote ASCII Dinâmico: O GatIA não é apenas um nome; ele é representado por um mascote
     ASCII que muda de estado (descansando, alerta, processando), criando uma conexão mais
     amigável e "viva" com o desenvolvedor durante longas sessões de depuração.

  📂 Visão de Workspace (Context Awareness)

  O GatIA gera automaticamente um Manifesto de Projeto (PortManifest) que mapeia toda a
  estrutura de diretórios e arquivos Python. Esse manifesto é injetado como instrução mestre
  (System Instruction) na IA, dando a ela consciência espacial imediata do projeto:
   - Ela sabe quais arquivos existem.
   - Ela entende a responsabilidade de cada módulo.
   - Ela navega entre subsistemas de forma lógica.

  ---

  Resumo do Diferencial:
  Enquanto outros assistentes são apenas "janelas de chat", o GatIA é um copiloto integrado.
  Ele é capaz de ler seu código, entender a arquitetura, propor mudanças e aplicá-las com a sua
  supervisão — tudo isso dentro de um ambiente visualmente atraente que respeita os padrões de
  estética dos desenvolvedores modernos.
