import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import os
import json

def clean_text(text):
    if not text:
        return "N/A"
    text = text.replace('\xa0', ' ').replace('&nbsp', ' ')
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def scrape_universal(output_file="imoveis_salvador_universal.csv"):
    with open('bairros_salvador.json', 'r') as f:
        bairros_data = json.load(f)
    
    # Configurações de busca
    tipos_imovel = ["apartamento", "casa"]
    tipos_transacao = ["venda", "locacao"]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36"
    }
    
    all_imoveis = []
    
    print(f"=== INICIANDO CAPTAÇÃO UNIVERSAL ===")
    
    for t_imovel in tipos_imovel:
        for t_transacao in tipos_transacao:
            print(f"\n>>> Captando: {t_imovel.upper()} para {t_transacao.upper()}")
            
            for bairro_info in bairros_data:
                bairro_nome = bairro_info['nome']
                bairro_slug = bairro_info['slug']
                
                # URL dinâmica: ex: http://www.imoveissalvador.com.br/casa-locacao-salvador_ba-pituba
                url_base = f"http://www.imoveissalvador.com.br/{t_imovel}-{t_transacao}-salvador_ba-{bairro_slug}"
                
                last_page_content_hash = None
                for page in range(1, 6): # Limite de 5 páginas por categoria/bairro para ser rápido
                    url = f"{url_base}?pagina={page}"
                    
                    try:
                        response = requests.get(url, headers=headers, timeout=15)
                        if response.status_code != 200: break
                        
                        soup = BeautifulSoup(response.content, 'html.parser')
                        items = soup.find_all('div', class_='row')
                        real_items = [i for i in items if i.find('h2', class_='titulo')]
                        
                        if not real_items: break
                        
                        current_page_content = "".join([i.find('h2', class_='titulo').get_text() for i in real_items])
                        if current_page_content == last_page_content_hash: break
                        last_page_content_hash = current_page_content
                        
                        for item in real_items:
                            all_imoveis.append({
                                'Bairro': bairro_nome,
                                'Tipo': t_imovel.capitalize(),
                                'Transação': 'Venda' if t_transacao == 'venda' else 'Aluguel',
                                'Título': clean_text(item.find('h2', class_='titulo').get_text()),
                                'Preço': clean_text(item.find('span', itemprop='price').get_text()) if item.find('span', itemprop='price') else "N/A",
                                'Características': clean_text(item.find('div', class_='opcionais').get_text()) if item.find('div', class_='opcionais') else "N/A",
                                'Link': "http://www.imoveissalvador.com.br" + item.find('a', href=True)['href'] if item.find('a', href=True) else "N/A",
                                'Fonte': 'Imóveis Salvador'
                            })
                        
                        time.sleep(0.1)
                    except:
                        break
                
            # Salvar progresso por categoria
            df_temp = pd.DataFrame(all_imoveis)
            df_temp.drop_duplicates(subset=['Título', 'Link'], inplace=True)
            df_temp.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"  Total acumulado: {len(df_temp)} imóveis.")

    return len(all_imoveis)

if __name__ == "__main__":
    scrape_universal()
