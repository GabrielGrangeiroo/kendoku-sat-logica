# Kendoku em Logica Proposicional e SAT

Projeto do trabalho de Logica para Ciencia da Computacao. O programa cria
instancias de Kendoku, codifica as regras em FNC e escreve arquivos no formato
DIMACS aceito por SAT solvers.

Integrantes: Gabriel Alexandre Grangeiro e Isaías Moniz da Costa Fernandes.

## Requisitos

- Python 3.10 ou mais recente;
- CaDiCaL ou Kissat para os experimentos oficiais;
- nenhuma biblioteca Python externa.

## Gerar uma instancia

O parametro e a ordem `N` do tabuleiro:

```powershell
python gerador.py 4 > kendoku_4.cnf
```

O gerador aceita tamanhos de 2 a 9. As cinco instancias usadas no relatorio
possuem tamanhos de 3 a 7.

## Resolver com CaDiCaL

```powershell
cadical kendoku_4.cnf > modelo_4.txt
python decodificador.py 4 modelo_4.txt
```

Para gerar, resolver e medir automaticamente as cinco instancias:

```powershell
python executar_solver.py caminho/para/cadical
```

Quando o CaDiCaL estiver compilado dentro do WSL/Ubuntu:

```powershell
python executar_solver.py /home/gabriel/cadical/build/cadical --wsl
```

O arquivo `resultados/experimentos_oficiais.csv` sera criado com as contagens,
o resultado e o tempo de cada execucao. Para Kissat, basta informar o caminho
do executavel correspondente.

Os resultados entregues foram obtidos com o CaDiCaL 3.0.1 compilado no
WSL/Ubuntu. Todas as cinco instancias foram classificadas como SAT e tiveram
seus modelos reconstruidos e validados.

## Validacao sem solver externo

O arquivo `solver_simples.py` contem um DPLL didatico. Ele existe para testar o
projeto em uma instalacao limpa, mas nao substitui CaDiCaL ou Kissat na tabela
final do trabalho.

```powershell
python gerador.py 4 > kendoku_4.cnf
python solver_simples.py kendoku_4.cnf > modelo_4.txt
python decodificador.py 4 modelo_4.txt
```

O comando abaixo repete a validacao local das cinco instancias:

```powershell
python experimentos.py
```

## Testes

```powershell
python -m unittest discover -v
```

Os testes verificam a cobertura das gaiolas, a consistencia do cabecalho
DIMACS e a reconstrucao de uma solucao valida para os cinco tamanhos.

## Estrutura

- `kendoku.py`: modelo das instancias e codificacao em FNC;
- `gerador.py`: interface que escreve DIMACS na saida padrao;
- `decodificador.py`: transforma o modelo SAT em tabuleiro;
- `executar_solver.py`: executa CaDiCaL/Kissat e mede os experimentos;
- `solver_simples.py`: DPLL de apoio para validacao local;
- `experimentos.py`: validacao automatica sem dependencias externas;
- `tests/`: testes automatizados;
- `resultados/`: CNFs, modelos e tabelas produzidos pelos experimentos;
- `relatorio/`: versoes editavel e PDF do relatorio.

## Codificacao resumida

A variavel `x(i,j,v)` significa que a celula da linha `i` e coluna `j` recebe o
valor `v`. A funcao de mapeamento e:

```text
x(i,j,v) = (i*N + j)*N + v
```

com indices de linha e coluna iniciados em zero e valores iniciados em um.
Celulas, linhas e colunas usam a codificacao `exactly-one` por pares. Para cada
gaiola, o programa enumera as tuplas que satisfazem sua operacao e cria uma
variavel auxiliar seletora para cada tupla permitida.
