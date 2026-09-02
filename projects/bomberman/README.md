# Bomberman Mini (Python + Pygame)

Uma pequena réplica do clássico *Bomberman*, feita em Python com [Pygame](https://www.pygame.org/), como projeto de portfólio.

## Funcionalidades

- Mapa gerado com paredes fixas e blocos destrutíveis aleatórios
- Movimentação suave (pixel a pixel) com colisão contra paredes e bombas
- Bombas com temporizador, explosão em cruz e **reação em cadeia** entre bombas
- Blocos destrutíveis que podem soltar power-ups:
  - 🟡 Aumenta o alcance da explosão
  - 🔵 Aumenta o número máximo de bombas simultâneas
- Inimigos com movimentação aleatória, eliminados pela explosão
- Sistema de vidas, pontuação e respawn com invulnerabilidade temporária
- Condições de vitória (todos os inimigos eliminados) e derrota (vidas zeradas)

## Como jogar

```bash
pip install -r requirements.txt
python bomberman.py
```

### Controles

| Tecla            | Ação            |
| ---------------- | --------------- |
| Setas / WASD      | Mover           |
| Espaço           | Plantar bomba   |
| R                | Reiniciar (fim de jogo) |
| ESC              | Sair            |

## Estrutura

```
bomberman/
├── bomberman.py     # Código do jogo (grid, entidades, loop principal)
├── requirements.txt # Dependência (pygame)
└── README.md
```

## Tecnologias

- Python 3
- Pygame

---

Projeto feito para fins de estudo e portfólio, inspirado no clássico Bomberman da Hudson Soft/Konami.
