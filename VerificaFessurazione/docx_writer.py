# -*- coding: utf-8 -*-
"""
docx_writer.py
Generatore minimale di documenti Microsoft Word (.docx) basato solo sulla
libreria standard di Python (zipfile + struct): nessuna installazione di
python-docx o di altri pacchetti, nessun bisogno di Word per creare il file.

Supporta: titoli, paragrafi (con grassetto/corsivo/colore/allineamento),
tabelle con intestazione e celle colorate, immagini PNG inline, interruzioni
di pagina. E' sufficiente per la relazione di calcolo dell'applicazione.

Il file prodotto è un normale .docx apribile con Word, LibreOffice, Pages,
Google Documenti.
"""
import os
import struct
import zipfile
import re
from datetime import datetime

EMU_PER_PX_96 = 9525          # 1 px a 96 dpi = 9525 EMU
TWIP_PER_CM = 567


def _esc(text) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def png_size(path: str) -> tuple:
    """Dimensioni (larghezza, altezza) in pixel di un PNG, senza dipendenze."""
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Non è un file PNG: {path}")
    w, h = struct.unpack(">II", head[16:24])
    return int(w), int(h)


class DocxWriter:
    """Costruisce un documento .docx aggiungendo blocchi in sequenza."""

    def __init__(self, titolo="Relazione di calcolo", autore="", dpi_immagini=192):
        self.titolo = titolo
        self.autore = autore
        self.dpi_immagini = dpi_immagini
        self._body = []
        self._images = []            # (rel_id, nome_interno, percorso)
        self._img_counter = 0

    def title(self, text):
        self._body.append(f'<w:p><w:pPr><w:pStyle w:val="Title"/><w:jc w:val="center"/></w:pPr><w:r><w:t>{_esc(text)}</w:t></w:r></w:p>')

    def equation(self, text):
        # Native Office Math text remains editable and sharp at any zoom.
        text=text.replace(',ᵢ',',i').replace('ᵢ','_i')
        nodes=[];previous=0
        for match in re.finditer(r'([A-Za-zΑ-ωϕ]+)([⁰¹²³]?)_([A-Za-zΑ-ωϕ0-9]+(?:,[A-Za-zΑ-ωϕ0-9]+)*)(?:\^([0-9]+(?:,[0-9]+)?|[A-Za-zΑ-ωϕ]+))?',text):
            if match.start()>previous:
                nodes.append(f'<m:r><m:t xml:space="preserve">{_esc(text[previous:match.start()])}</m:t></m:r>')
            base=f'<m:e><m:r><m:t>{_esc(match[1])}</m:t></m:r></m:e>'
            sub=f'<m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>{_esc(match[3])}</m:t></m:r></m:sub>'
            exponent=match[4] or match[2].translate(str.maketrans('⁰¹²³','0123'))
            if exponent:
                sup=f'<m:sup><m:r><m:t>{_esc(exponent)}</m:t></m:r></m:sup>'
                nodes.append('<m:sSubSup>'+base+sub+sup+'</m:sSubSup>')
            else:nodes.append('<m:sSub>'+base+sub+'</m:sSub>')
            previous=match.end()
        if previous<len(text):nodes.append(f'<m:r><m:t xml:space="preserve">{_esc(text[previous:])}</m:t></m:r>')
        self._body.append('<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="140"/></w:pPr><m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'+''.join(nodes)+'</m:oMath></w:p>')

    # ------------------------------------------------------------- contenuti
    def heading(self, testo, livello=1):
        stile = {1: "Titolo1", 2: "Titolo2", 3: "Titolo3"}.get(livello, "Titolo1")
        self._body.append(
            f'<w:p><w:pPr><w:pStyle w:val="{stile}"/></w:pPr>'
            f'<w:r><w:t xml:space="preserve">{_esc(testo)}</w:t></w:r></w:p>'
        )

    def paragraph(self, testo="", bold=False, italic=False, size=None,
                  color=None, align=None, space_after=120):
        rpr = ""
        if bold:
            rpr += "<w:b/>"
        if italic:
            rpr += "<w:i/>"
        if color:
            rpr += f'<w:color w:val="{color}"/>'
        if size:
            rpr += f'<w:sz w:val="{int(size * 2)}"/>'
        rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        jc = f'<w:jc w:val="{align}"/>' if align else ""
        keep = '<w:keepNext/>' if bold else ''
        ppr = f'<w:pPr>{jc}{keep}<w:spacing w:after="{space_after}"/></w:pPr>'
        run = (f'<w:r>{rpr}<w:t xml:space="preserve">{_esc(testo)}</w:t></w:r>'
               if testo else "")
        self._body.append(f"<w:p>{ppr}{run}</w:p>")

    def image(self, path, larghezza_cm=None, align="center"):
        """Inserisce un PNG inline. Se larghezza_cm è None usa i dpi impostati."""
        if not os.path.isfile(path):
            return
        self._img_counter += 1
        rid = f"rIdImg{self._img_counter}"
        nome = f"image{self._img_counter}.png"
        self._images.append((rid, nome, path))
        w_px, h_px = png_size(path)
        if larghezza_cm:
            cx = int(larghezza_cm * 360000)
            cy = int(cx * h_px / w_px)
        else:
            scala = 96.0 / float(self.dpi_immagini)
            cx = int(w_px * scala * EMU_PER_PX_96)
            cy = int(h_px * scala * EMU_PER_PX_96)
        jc = f'<w:jc w:val="{align}"/>' if align else ""
        self._body.append(
            f'<w:p><w:pPr>{jc}<w:spacing w:before="80" w:after="140"/></w:pPr><w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{self._img_counter}" '
            f'name="Formula {self._img_counter}"/><a:graphic '
            f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{self._img_counter}" name="{nome}"/>'
            f"<pic:cNvPicPr/></pic:nvPicPr>"
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch>'
            f"</pic:blipFill>"
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            f"</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
        )

    def table(self, righe, larghezze=None, intestazione=True, colori=None,
              allineamenti=None):
        """
        righe: lista di liste di stringhe (la prima è l'intestazione).
        larghezze: lista di larghezze in twips.
        colori: lista (per riga) di liste di colori esadecimali del testo (o None).
        allineamenti: lista di 'left'/'right'/'center' per colonna.
        """
        if not righe:
            return
        ncol = max(len(r) for r in righe)
        if not larghezze:
            larghezze = [int(9200 / ncol)] * ncol
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in larghezze)
        bordo = ('<w:tblBorders>'
                 + "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="D9D9D9"/>'
                           for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
                 + "</w:tblBorders>")
        xml = [f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/>{bordo}'
               f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
        for i, riga in enumerate(righe):
            is_head = intestazione and i == 0
            trpr = '<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' if is_head else "<w:trPr><w:cantSplit/></w:trPr>"
            celle = []
            for j in range(ncol):
                testo = riga[j] if j < len(riga) else ""
                shd = '<w:shd w:val="clear" w:fill="E8EEF5"/>' if is_head else ""
                align = (allineamenti[j] if allineamenti and j < len(allineamenti)
                         else ("left" if j == 0 else "right"))
                col = None
                if colori and i < len(colori) and colori[i] and j < len(colori[i]):
                    col = colori[i][j]
                rpr = "<w:b/>" if is_head else ""
                if col:
                    rpr += f'<w:color w:val="{col}"/>'
                rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
                celle.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{larghezze[j]}" w:type="dxa"/>{shd}'
                    f'<w:vAlign w:val="center"/></w:tcPr>'
                    f'<w:p><w:pPr><w:jc w:val="{align}"/>'
                    f'<w:spacing w:before="20" w:after="20"/></w:pPr>'
                    f'<w:r>{rpr}<w:t xml:space="preserve">{_esc(testo)}</w:t></w:r></w:p></w:tc>'
                )
            xml.append(f"<w:tr>{trpr}{''.join(celle)}</w:tr>")
        xml.append("</w:tbl>")
        # paragrafo vuoto dopo la tabella (richiesto da Word)
        xml.append('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')
        self._body.append("".join(xml))

    def page_break(self):
        self._body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def separator(self):
        self._body.append(
            '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" '
            'w:color="C3CEDA"/></w:pBdr><w:spacing w:after="160"/></w:pPr></w:p>'
        )

    # ------------------------------------------------------------- salvataggio
    def save(self, path):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", self._content_types())
            z.writestr("_rels/.rels", _RELS_ROOT)
            z.writestr("docProps/core.xml", self._core_props())
            z.writestr("docProps/app.xml", _APP_PROPS)
            z.writestr("word/styles.xml", _STYLES)
            z.writestr("word/footer1.xml", '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="right"/></w:pPr><w:r><w:rPr><w:sz w:val="16"/></w:rPr><w:t xml:space="preserve">Verifica fessurazione v1.0    Pagina </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>')
            z.writestr("word/_rels/document.xml.rels", self._doc_rels())
            z.writestr("word/document.xml", self._document())
            for _rid, nome, percorso in self._images:
                z.write(percorso, f"word/media/{nome}")
        return path

    def _content_types(self):
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
            "</Types>"
        )

    def _core_props(self):
        now = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f"<dc:title>{_esc(self.titolo)}</dc:title>"
            f"<dc:creator>{_esc(self.autore)}</dc:creator>"
            f"<cp:lastModifiedBy>{_esc(self.autore)}</cp:lastModifiedBy>"
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
            "</cp:coreProperties>"
        )

    def _doc_rels(self):
        rels = ['<Relationship Id="rIdStyles" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
                'Target="styles.xml"/>']
        rels.append('<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>')
        for rid, nome, _p in self._images:
            rels.append(
                f'<Relationship Id="{rid}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="media/{nome}"/>'
            )
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + "".join(rels) + "</Relationships>")

    def _document(self):
        sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/><w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1417" '
                'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document '
            'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
            "<w:body>" + "".join(self._body) + sect + "</w:body></w:document>"
        )


_RELS_ROOT = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
    '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
    "</Relationships>"
)

_APP_PROPS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
    'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
    "<Application>Verifica Ancoraggi</Application></Properties>"
)

_STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    "<w:docDefaults><w:rPrDefault><w:rPr>"
    '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="20"/>'
    "</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>"
    '<w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
    "</w:docDefaults>"
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normale">'
    '<w:name w:val="Normal"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Titolo1"><w:name w:val="heading 1"/>'
    '<w:basedOn w:val="Normale"/><w:pPr><w:keepNext/>'
    '<w:spacing w:before="320" w:after="140"/><w:outlineLvl w:val="0"/></w:pPr>'
    '<w:rPr><w:rFonts w:ascii="Calibri Light" w:hAnsi="Calibri Light"/><w:b/>'
    '<w:color w:val="000000"/><w:sz w:val="32"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Titolo2"><w:name w:val="heading 2"/>'
    '<w:basedOn w:val="Normale"/><w:pPr><w:keepNext/>'
    '<w:spacing w:before="260" w:after="120"/><w:outlineLvl w:val="1"/></w:pPr>'
    '<w:rPr><w:b/><w:color w:val="000000"/><w:sz w:val="26"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Titolo3"><w:name w:val="heading 3"/>'
    '<w:basedOn w:val="Normale"/><w:pPr><w:keepNext/>'
    '<w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="2"/></w:pPr>'
    '<w:rPr><w:b/><w:color w:val="000000"/><w:sz w:val="22"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normale"/><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="160"/></w:pPr><w:rPr><w:b/><w:color w:val="000000"/><w:sz w:val="36"/></w:rPr></w:style>'
    "</w:styles>"
)
