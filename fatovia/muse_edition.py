"""Read the original, versioned Politizei markdown. Private production only."""
import argparse, hashlib, re, json
from datetime import date
from pathlib import Path


def parse(raw, day):
    text=raw.decode("utf-8").replace("\r\n","\n")
    prefix,*blocks=re.split(r"(?m)^## (?=(?:Carrossel|Reel)\s*[—–:-]\s*)",text)
    if day.strftime("%d/%m/%Y") not in prefix or not blocks:
        raise ValueError("Missing issue date or pieces")
    context=re.search(r'## 1\) CONTEXTO FIXO.*?```text\n(.*?)\n```',prefix,re.S)
    if not context:
        raise ValueError("Missing fixed editorial instructions")
    result={"date":day.isoformat(),"publish_allowed":False,"author":"Muse","space":"Politizei",
            "source_sha256":hashlib.sha256(raw).hexdigest(),"context":context[1],"pieces":[]}
    for block in blocks:
        name=block.splitlines()[0]
        row={"name":name,"publish_allowed":False,"problems":[]}
        body,_,rest=block.partition("## Legenda pronta")
        caption,*notes=re.split(r"(?m)^## Notas",rest,maxsplit=1)
        row["caption"]=caption.strip().removesuffix("---").strip()
        row["notes"]=notes[0].strip() if notes else ""
        if not row["caption"]:row["problems"].append("missing_caption")
        if not re.search(r"(?i)fontes|https://",rest):row["problems"].append("missing_sources")
        if name.startswith("Carrossel"):
            cards=re.split(r"(?m)^\*\*Card (\d+)\*\*\s*",body)[1:]
            row.update(format="carousel",cards=[s.strip() for s in cards[1::2]])
            if cards[::2]!=list("1234567") or not all(row["cards"]):row["problems"].append("invalid_cards")
        else:
            head,_,script=body.partition("## Narração final")
            direction=re.search(r"(?m)^\*\*Direção visual[^*]*\*\*\s*(.+)$",head)
            if direction:row["direction"]=direction.group(1).strip()
            script=re.sub(r"(?i)\s*\(\d+ palavras[;,] duração estimada de [\d,.]+ segundos?\.?\)\s*$","",script)
            row.update(format="reel",script=script.strip(),opening=head.partition("## Texto de tela (abertura)")[2].strip())
            if not script.strip() or not row["opening"]:row["problems"].append("missing_script_or_opening")
        if len(row["caption"])>2200:row["delivery_note"]="caption_over_2200"
        result["pieces"].append(row)
    return result


def load_day(day):
    return parse(Path("intake/politizei",day.isoformat()+".md").read_bytes(),day)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("day",type=date.fromisoformat)
    print(json.dumps(load_day(parser.parse_args().day),ensure_ascii=False,indent=2))
