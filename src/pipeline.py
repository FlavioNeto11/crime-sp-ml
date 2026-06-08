#!/usr/bin/python3

import glob
import pandas as pd
import unicodedata
from datetime import datetime, date, time
from joblib import Parallel, delayed

def import_excel_data(pattern_path : str, skip_sheets: int = 0):
    """
    Importa em um dataframe o conteúdo dos arquivos Excel da SSP/SP

    Parâmetros:
      pattern_path (str): O padrão que será utilizado para o nome dos arquivos
      skip_sheets (int): A partir de qual aba serão importados os dados

    Retorno
      concat_df (pd.DataFrame): Dataframe com o conteúdo dos Excels indicados
    """
    file_paths = glob.glob(pattern_path)

    def load_excel_file(file_path):
        # Aqui é lido e interpretado o arquivo Excel. Ele está separado
        # do `pd.read_excel` porque assim ele é carregado na memória apenas
        # uma vez.
        print(f"\t{file_path}")
        xlsf = pd.ExcelFile(file_path)

        # O parâmetro `sheet_name` pode ser uma lista com as abas
        # dentro do arquivo XLSX mas é mais fácil fazer a concatenação
        # uma de cada vez
        parallel_sheets = Parallel(n_jobs=-1)(
                delayed(pd.read_excel)(
                    xlsf, 
                    header=0, 
                    sheet_name=sheet_name
                ) for sheet_name in xlsf.sheet_names[skip_sheets:])
        concat_sheets_df = pd.concat(parallel_sheets, ignore_index=True)

        return concat_sheets_df

    parallel_dfs = Parallel(n_jobs=-1)(
            delayed(load_excel_file)(file_path) for file_path in file_paths)
    concat_df = pd.concat(parallel_dfs, ignore_index=True)

    return concat_df


def convert_string_to_time(original_time):
    """
    Converte strings no formato HH:MM:SS* para datetime.time

    Parâmetros:
      original_time: A entrada pode ser qualquer tipo, mas apenas os dados
      do tipo str serão convertidos

    Retorno:
      datetime.time: Se a entrada foi uma string no formato HH:MM:SS*
    """
    hhmmss = original_time
    if original_time is str:
        hhmmss = datetime.time(int(hour[0:2]),int(hour[3:5]),int(hour[6:8]))
    return hhmmss


def convert_something_to_int(original_data):
    """
    Converte a entrada de vários tipos diferentes em inteiros.

    Parâmetros:
        original_data: A entrada pode ser qualquer de qualquer tipo

    Retorno:
        ret_int: Se a entrada já for um inteiro, retorna ele mesmo.
                 Se a entrada for um float, é convertido para inteiro.
                 Se for qualquer outra coisa, retorna 0 (zero).
    """
    if original_data is int:
        return original_data

    if original_data is float:
        ret_int = int(original_data)
    else:
        ret_int = int(0.0)

    return ret_int


def convert_to_plain_uppercase(original_text):
    """
    Converte as strings de entrada em maiúsculas e sem acento.

    Parâmetros:
        original_text: A entrada deve ser algum tipo conversível em string

    Retorno:
        plain_text: Texto plano em maiúsculas e sem diacríticos
    """
    decoded_text = unicodedata.normalize('NFKD', str(original_text))
    plain_text = ''.join(
            [char for char in decoded_text if not unicodedata.combining(char)])
    return plain_text.upper()


def main():

    """
    O primeiro passo é a carga dos arquivos fornecidos pela SSP/SP.

    Como esses arquivos são razoavelmente grandes e demoram para ser
    baixados, o execução do pipeline lê apenas arquivos locais, que devem
    salvos com antecedência no diretório `../data/raw` (ou em outro que
    seja informado em tempo de execução.
    """
    print("1. Carregando os dados dos arquivos da SSP/SP:")
    df_original = import_excel_data("../data/raw/SPDadosCriminais_202*.xlsx", 
                                    skip_sheets=1)


    """
    Antes de começar qualquer trabalho de ajuste e limpeza de dados, vamos
    reduzir o `df_original` ao nosso escopo definido: a cidade de São Paulo.

    Infelizmente existem dois campos com a informação da cidade, alguns dos
    arquivos da SSP/SP têm `CIDADE` e outros usam `NOME_MUNICIPIO`; mas,
    felizmente, todos eles têm o campo `COD IBGE`, e o código do IBGE para
    o município de São Paulo é 3550308, segundo o próprio site do instituto
    (https://www.ibge.gov.br/explica/codigos-dos-municipios.php) 
    """
    print("2. Filtrando pelo município de São Paulo: ", end='')
    df_original = df_original[df_original["COD IBGE"] == 3550308]
    print("OK")

    """
    Juntando todos os arquivos, essas são as colunas do DataFrame unificado:

        ```
        NOME_DEPARTAMENTO                          object
        NOME_SECCIONAL                             object
        NOME_DELEGACIA                             object
        NOME_MUNICIPIO                             object
        NUM_BO                                     object
        ANO_BO                                      int64
        DATA_REGISTRO                      datetime64[ns]
        DATA_OCORRENCIA_BO                         object
        HORA_OCORRENCIA_BO                         object
        DESC_PERIODO                               object
        DESCR_TIPOLOCAL                            object
        DESCR_SUBTIPOLOCAL                         object
        BAIRRO                                     object
        LOGRADOURO                                 object
        NUMERO_LOGRADOURO                          object
        LATITUDE                                   object
        LONGITUDE                                  object
        NOME_DELEGACIA_CIRCUNSCRICAO               object
        NOME_DEPARTAMENTO_CIRCUNSCRICAO            object
        NOME_SECCIONAL_CIRCUNSCRICAO               object
        NOME_MUNICIPIO_CIRCUNSCRICAO               object
        RUBRICA                                    object
        DESCR_CONDUTA                              object
        NATUREZA_APURADA                           object
        MES_ESTATISTICA                             int64
        ANO_ESTATISTICA                             int64
        CMD                                        object
        BTL                                        object
        CIA                                        object
        COD IBGE                                   object
        NOME_DELEGACIA_CIRCUNSCRIÇÃO               object
        NOME_DEPARTAMENTO_CIRCUNSCRIÇÃO            object
        NOME_SECCIONAL_CIRCUNSCRIÇÃO               object
        NOME_MUNICIPIO_CIRCUNSCRIÇÃO               object
        CIDADE                                     object
        DATA_COMUNICACAO_BO                        object
        DESCR_PERIODO                              object
        ```

    As quatro colunas com `CIRCUNSCRIÇÃO` no nome tem duas versões, uma
    com e outra sem os acentos no nome.

    Também estão duplicadas: `DESC_PERIODO` e `DESCR_PERIODO`; e as menos
    evidentes: `NOME_MUNICIPIO` e `CIDADE`.

    Agora começar os ajustes e limpeza de dados.
    
    A limpeza começa removendo as colunas com dados que não serão utilizados:
    """
    to_drop = []

    # CIDADE, NOME_MUNICIPIO e COD IBGE não tem mais utilidade agora que os
    # dados já foram filtrados por município:
    to_drop.extend(["CIDADE", "NOME_MUNICIPIO", "COD IBGE"])

    # Para data e hora utilizaremos os dados que estão em:
    # DATA_OCORRENCIA_BO, HORA_OCORRENCIA_BO e DESC[R]_PERIODO. As outras
    # colunas de data e hora devem ser removidas:
    to_drop.extend([
        "ANO_BO", 
        "DATA_REGISTRO", 
        "DATA_COMUNICACAO_BO",
        "MES_ESTATISTICA",
        "ANO_ESTATISTICA"]
    )

    # Os dados da referentes a Polícia Civil (delegacia, número do BO, etc)
    # não serão utilizados e podem ser removidos:
    to_drop.extend([
        "NOME_DELEGACIA_CIRCUNSCRICAO",
        "NOME_DEPARTAMENTO_CIRCUNSCRICAO",
        "NOME_SECCIONAL_CIRCUNSCRICAO",
        "NOME_MUNICIPIO_CIRCUNSCRICAO",
        "NOME_DELEGACIA_CIRCUNSCRIÇÃO",
        "NOME_DEPARTAMENTO_CIRCUNSCRIÇÃO",
        "NOME_SECCIONAL_CIRCUNSCRIÇÃO",
        "NOME_MUNICIPIO_CIRCUNSCRIÇÃO",
        "NOME_DEPARTAMENTO",
        "NOME_SECCIONAL",
        "NOME_DELEGACIA",
        "NUM_BO"]
    )

    # As colunas `RUBRICA` e `NATUREZA_APURADA` contém o mesmo tipo de
    # informação, qual crime foi cometido. Porém a `RUBRICA` tem uma
    # variabilidade bem maior (maiúsculas, minúsculas, ordem dos termos,
    # etc), `NATUREZA_APURADA` é tem os dados mais padronizados.
    to_drop.extend([
        "RUBRICA"]
    )

    print("3. Removendo colunas que não serão utilizadas: ", end='')
    df_original.drop(columns=to_drop, inplace=True, errors='ignore')
    print("OK")

    """
    Depois das remoções de colunas que não serão utilizadas, algumas
    transformações, para tornar os dados mais fáceis de trabalhar.
    """

    # Unificar as colunas `DESCR_PERIODO` e `DESC_PERIODO` na
    # `DESCR_PERIODO` que fica no mesmo padrão das outras colunas
    # de descrição
    print("4. Unificando as descrições do período: ", end='')
    if "DESC_PERIODO" in df_original.columns:
        if "DESCR_PERIODO" in df_original.columns:
            df_original["DESCR_PERIODO"] = df_original["DESCR_PERIODO"].fillna(
                    df_original["DESC_PERIODO"])
        else:
            df_original["DESCR_PERIODO"] = df_original["DESC_PERIODO"]
        df_original.drop(columns="DESC_PERIODO", inplace=True)
    print("OK")

    # A coluna `HORA_OCORRENCIA_BO` não é lá muito padronizada e tem dados
    # no formato HH:MM:SS e HH:MM:SS.s+ o primeiro está convertido para
    # datetime.time automaticamente, o segundo precisa ser convertido.
    # Essa transformação preserva os NaN
    print("5. Convertendo os dados de horário para o tipo correto: ", end='')
    df_original["HORA_OCORRENCIA_BO"] = df_original["HORA_OCORRENCIA_BO"].apply(
            convert_string_to_time)
    print("OK")

    # A coluna `NUMERO_LOGRADOURO` está com os números no tipo float, mas
    # número de rua são inteiros. Não existe a casa 23.7 da rua.
    print("6. Convertendo os números da rua para o tipo correto: ", end='')
    df_original["NUMERO_LOGRADOURO"] = df_original["NUMERO_LOGRADOURO"].apply(
            convert_something_to_int)
    print("OK")

    # Padroniza as colunas `BAIRRO`, `LOGRADOURO` e `NATUREZA_APURADA` para 
    # maiúsculas e sem acentos.
    print("7. Remover acentos e mudar para maiúsculas: ", end='')
    to_convert = [ "BAIRRO", "LOGRADOURO", "NATUREZA_APURADA" ]
    for col_to_convert in to_convert:
        df_original[col_to_convert] = df_original[col_to_convert].apply(
                convert_to_plain_uppercase)
    print("OK")

    # `LOGRADOURO` será utilizado para gerar outros dados, importante reforçar
    # a padronização. Algumas vezes o `LOGRADOURO` está junto com o 
    # `NUMERO_LOGRADOURO`, na mesma coluna.
    print("8. Remover informação de número da rua do local errado: ", end='')
    df_original["LOGRADOURO"] = df_original["LOGRADOURO"].str.replace(
            r'([A-Z0-9-_ ]+),(.*)', r'\1', 
            regex=True
    )
    print("OK")

    # `LATITUDE` e `LONGITUDE` são importantes para as nossas análises,
    # infelizmente uma série de linhas não tem essas informações.
    #
    # Várias linhas tem o valor `NUL,L`, aqui substituímos por NaN
    print("9. Preencher os dados faltantes de LATITUDE e LONGITUDE: ")
    df_original.replace('NUL,L', pd.NA, inplace=True)

    # As linhas são agrupadas pelo `LOGRADOURO` e os que estiverem
    # com NaN na `LATITUDE` ou `LONGITUDE` são substituídas pela 
    # última informação válida coletada no mesmo `LOGRADOURO`
    print("\t- Com base no LOGRADOURO: ", end='')
    df_original[['LATITUDE','LONGITUDE']] = df_original.groupby(
            'LOGRADOURO')[['LATITUDE','LONGITUDE']].ffill()
    print("OK")

    # As linhas são agrupadas pelo `BAIRRO` e os que estiverem
    # com NaN na `LATITUDE` ou `LONGITUDE` são substituídas pela 
    # última informação válida coletada no mesmo `BAIRRO`
    print("\t- Com base no BAIRRO: ", end='')
    df_original[['LATITUDE','LONGITUDE']] = df_original.groupby(
            'BAIRRO')[['LATITUDE','LONGITUDE']].ffill()
    print("OK")

    # O que mesmo assim está como NaN na `LATITUDE` ou `LONGITUDE`
    # é dropado
    df_original = df_original.dropna(subset=['LATITUDE','LONGITUDE'])

    print("10. Escrevendo os dados processados: ")
    print(f"\t../data/processed/SPDadosCriminais_2022a2026.csv: ", end='')
    df_original.to_csv("../data/processed/SPDadosCriminais_2022a2026.csv")
    print("OK")

main()
