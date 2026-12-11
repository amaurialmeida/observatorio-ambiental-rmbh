# Perfis de acesso e limite de tentativas

Entre em **Configurações → Administração** com a sua senha. A senha define o perfil.

| Perfil | Secret (Streamlit → Settings → Secrets) | O que vê |
| --- | --- | --- |
| Visitante | nenhum | só o que está visível a todos |
| Usuário | `USER_PASSWORD` (opcional) | também o que foi marcado "oculto ao público" |
| Administrador | `ADMIN_PASSWORD` | tudo, mais os botões de visibilidade |
| Administrador 2 | `ADMIN2_PASSWORD` (opcional) | igual ao administrador |

```toml
ADMIN_PASSWORD  = "senha-forte-1"
ADMIN2_PASSWORD = "senha-forte-2"
USER_PASSWORD   = "senha-do-usuario"
```
Use três senhas diferentes. Se duas forem iguais, vale o perfil de maior poder.

## Botões de visibilidade (só administradores)
Cada clique passa ao próximo estado: **visível a todos → oculto ao público (usuários veem) → só administradores → visível a todos**.
O arquivo `data/visibilidade.json` guarda `ocultos` (nível 1) e `so_admin` (nível 2). Arquivos antigos continuam valendo.

## Limite de tentativas
- Por sessão: 5 erros seguidos bloqueiam por 15 min; cada novo bloqueio dobra o tempo (máximo 2 h).
- Global: 20 erros em 15 min, somando todas as sessões, bloqueiam o login de todos por 15 min.
- O contador global fica na memória do servidor; reiniciar o app o zera. O Streamlit não informa o IP do visitante.
- Nada de senha é gravado no repositório.

## Aviso de fonte fora do ar
Quando uma fonte ao vivo (INMET, Open-Meteo, InfoDengue, NASA FIRMS) não responde, aparece uma faixa vermelha no topo da tela;
se só falhou a última consulta e há resultado bom anterior, a faixa é amarela. O app nunca preenche o dado com estimativa.
