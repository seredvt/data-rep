from datetime import datetime, timezone
import requests
from flask import Flask, render_template, request, url_for, flash, redirect, session, make_response, jsonify,abort
from waitress import serve
import os

app = Flask(__name__)

app.config['SECRET_KEY'] = os.urandom(64)


BASE_URL = "http://www.viaggiatreno.it/infomobilita/resteasy/viaggiatreno"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def get_stato_treno(numero_treno: str | int) -> dict | None:
    numero_treno = str(numero_treno).strip()

    # 1. Recupera stazione di origine e data di partenza (in millisecondi)
    url_cerca = f"{BASE_URL}/cercaNumeroTreno/{numero_treno}"
    resp_cerca = requests.get(url_cerca, headers=HEADERS, timeout=10)
    resp_cerca.raise_for_status()

    info_treno = resp_cerca.json()
    print(info_treno)
    if not info_treno or not info_treno.get("codLocOrig"):
        return None

    cod_orig = info_treno["codLocOrig"]
    millis_data = info_treno["millisDataPartenza"]

    # 2. Recupera l'andamento dettagliato e il ritardo
    url_andamento = f"{BASE_URL}/andamentoTreno/{cod_orig}/{numero_treno}/{millis_data}"
    resp_andamento = requests.get(url_andamento, headers=HEADERS, timeout=10)
    resp_andamento.raise_for_status()

    dati = resp_andamento.json()
    print(dati)
    # Estrazione dei campi principali
    ultimo_rilevamento_ts = dati.get("oraUltimoRilevamento")
    ultimo_rilevamento = (
        datetime.fromtimestamp(ultimo_rilevamento_ts / 1000, tz=timezone.utc).astimezone().strftime("%H:%M")
        if ultimo_rilevamento_ts
        else "N/D"
    )

    fermate_sintesi = [
        {
            "stazione": f.get("stazione"),
            "arrivo_previsto": _fmt_ms(f.get("arrivo_teorico")),
            "arrivo_reale": _fmt_ms(f.get("arrivoReale")),
            "ritardo_arrivo_min": f.get("ritardoArrivo"),
        }
        for f in dati.get("fermate", [])
    ]

#     return {
#         "numero_treno": dati.get("numeroTreno"),
#         "categoria": dati.get("categoriaDescrizione") or dati.get("compNumeroTreno"),
#         "origine": dati.get("origine"),
#         "destinazione": dati.get("destinazione"),
#         "ritardo_minuti": dati.get("ritardo"),
#         "stazione_ultimo_rilevamento": dati.get("stazioneUltimoRilevamento"),
#         "ora_ultimo_rilevamento": ultimo_rilevamento,
#         "nonPartito": dati.get("nonPartito") ,
#         "provvedimento":dati.get("provvedimento"),
#         "fermate": fermate_sintesi,
#     }
    return dati


def _fmt_ms(ms: int | None) -> str | None:
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone().strftime("%H:%M")


@app.route("/", methods=("GET","POST"))
def app_tren():
    
    return render_template('index.html')

@app.route("/send_data", methods=("GET","POST"))
def info_treno():
    
    treno = request.form.get('treno')

    
 
    #try:
        #treno = "21845"  # Sostituisci con un numero di treno attivo
    stato = get_stato_treno(treno)

    if not stato:
       return f"Nessun dato trovato per il treno {treno}."
    else:
        js_treno = {'alertRitardo': f'{stato.get("alertRitardo")} -> True/False indica se per quel treno è attivo un avviso di criticità o anomalia legato al ritardo',
                    'arrivato': f'{stato.get("arrivato")} -> True/False indica se il treno ha completato la corsa raggiungendo la stazione di destinazione finale.',
                    'binarioEffettivoPartenzaDescrizione': f'{stato.get("binarioEffettivoPartenzaDescrizione")} ->',
                    'binarioProgrammatoPartenzaDescrizione':f'{stato.get("binarioProgrammatoPartenzaDescrizione")} -> Il valore leggibile all utente (es. "1", "2 Tronco", "5 Est"), quello che normalmente viene mostrato sul tabellone o nella scheda del treno',
                    'binarioProgrammatoArrivoDescrizione':f'{stato.get("binarioProgrammatoArrivoDescrizione")} -> Il valore leggibile all utente (es. "1", "2 Tronco", "5 Est"), quello che normalmente viene mostrato sul tabellone o nella scheda del treno',
                    'binarioEffettivoArrivoDescrizione': f'{stato.get("binarioEffettivoArrivoDescrizione")} -> Il valore leggibile all utente (es. "1", "2 Tronco", "5 Est"), quello che normalmente viene mostrato sul tabellone o nella scheda del treno',
                    'cambiNumero': f'{stato.get("cambiNumero")} -> elenca eventuali variazioni o sdoppiamenti del numero del treno lungo il percorso.',
                    'categoria' : f'{stato.get("categoria")} ->"REG", che sta per Regionale). Altri codici tipici nel sistema sono ad esempio "RV" (Regionale Veloce), "IC" (Intercity), "FR" (Frecciarossa), "FA" (Frecciargento), "FB" (Frecciabianca) o "EC" (Eurocity)',
                    'circolante' : f'{stato.get("circolante")} -> se il treno risulta attivo in circolazione (ovvero inserito e valido nell esercizio del giorno/data di riferimento, non soppresso o non circolante in quella giornata).',
                    #'compDurata':f'compDurata: {dati.get("compDurata")} ->'
                    #'compInStazioneArrivo':f'compInStazioneArrivo: {dati.get("compInStazioneArrivo") -> Array collegato allo stato "in stazione" in arrivo'
                    #'compInStazionePartenza':f'compInStazionePartenza: {dati.get("compInStazionePartenza") -> Array collegato allo stato "in stazione" in partenza'
                    #'compOraUltimoRilevamento': f'compOraUltimoRilevamento: {dati.get("compOraUltimoRilevamento") ->',
                    #'compOrarioPartenza': f'compOrarioPartenza: {dati.get("compOrarioPartenza") ->Orari in formato HH:MM mostrati per la corsa.',
                    #'compOrarioArrivo': f'compOrarioArrivo: {dati.get("compOrarioArrivo") ->Orari in formato HH:MM mostrati per la corsa.',
                    #'compOrientamento': f'compOrientamento: {dati.get("compOrientamento")[0] ->',
                    #'compRitardo': f'compRitardo: {dati.get("compRitardo")[0] ->',
                    #'compRitardoAndamento':f'compRitardoAndamento:{dati.get("compRitardo")[0] -> ',
                    #'compRitardoCorsaAttualizzataAndamento':f'compRitardoCorsaAttualizzataAndamento:{dati.get("compRitardoCorsaAttualizzataAndamento")[0] -> ',
                    'dataPartenza' : f'{stato.get("dataPartenza")} -> Rappresenta la data di partenza della corsa in formato stringa timestamp con parte oraria azzerata (00:00:00.0),',
                    'dataPartenzaTreno' : f' {stato.get("dataPartenzaTreno")} -> È la stessa data di riferimento espressa come epoch timestamp in millisecondi',
                    'dataPartenzaTrenoAsDate' : f' {stato.get("dataPartenzaTrenoAsDate")} -> È la versione "pulita" in formato YYYY-MM-DD, già pronta per essere letta o salvata senza dover tagliare la parte oraria.',
                    'descrizioneVCO' : f' {stato.get("descrizioneVCO")} -> spesso associata a Variazione Circolazione / Operativa o a specifiche comunicazioni/avvisi legati alla circolazione o al convoglio',

}
        
        
        
        
#             print(f"Treno {stato['numero_treno']} ({stato['origine']} -> {stato['destinazione']})")
#             print(f"Ritardo attuale: {stato['ritardo_minuti']} min")
#             print(f"Ultimo rilevamento: {stato['stazione_ultimo_rilevamento']} alle {stato['ora_ultimo_rilevamento']}")
#             
#             txt_treno = f"""Treno {stato['numero_treno']} ({stato['origine']} -> {stato['destinazione']})
#                         Ritardo attuale: {stato['ritardo_minuti']} min
#                         Ultimo rilevamento: {stato['stazione_ultimo_rilevamento']} alle {stato['ora_ultimo_rilevamento']}
# 
# """##ritardo, arrivato, inStazione, provvedimenti, anormalita) per la logica principale.
        return render_template('info.html', js_treno = js_treno)        
    #except:
        #return f'{treno} - non trovato oggi'    
    
    

if __name__ == "__main__":

        
# if __name__ == "__main__":
    #WSGI .server .. localhost:8080
    serve(app, host='0.0.0.0', port=5050, threads=100)