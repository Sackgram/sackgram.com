#!/usr/bin/env python3
"""Builds the fourteen-language pages of sackgram.com.

    python3 tools/build_pages.py /path/to/Sackgram-app
    python3 tools/build_pages.py --stores      # only /i/ and /download
    python3 tools/build_pages.py --m           # only /m/

Writes, for each of en ko de es fr id it ja pt ru th vi zh ar:
  home            /  and  /<lang>/                 from tools/home/<lang>.json
  privacy, terms  /privacy/ /terms/ and /<lang>/…  from the app repository's
                  docs/legal sources, converted verbatim
  delete-account  /delete-account/ (English, hand-written, kept as is apart
                  from its header and footer) and /<lang>/delete-account/,
                  built from that language's Privacy Policy 6-1~6-3, 6-8~6-10,
                  7-2 and 7-3, quoted verbatim
  invite          /i/  and  /<lang>/i/              from tools/invite/<lang>.json
  shared message  /m/ (one page, all fourteen)    from tools/m/strings.json
and adds the language list to the English-only pages (support/, company/,
404.html).

ADDED 2026-10-06 (Eric): twelve languages of equal weight. Every page lists all
twelve by their own names, at one size, in one order; nothing redirects by
browser language — the reader chooses. The English addresses Google Play
points at (/privacy/, /delete-account/) do not move.

ADDED 2026-11-17 (Eric): Thai (th) and Vietnamese (vi), the app's other two
languages, making fourteen. Their Privacy Policy and Terms are the app's own
th/vi documents, converted verbatim like the rest; their home and invite text
was translated from the English pages (which say the same as ko) with the
app's th/vi terms (ARB and docs/i18n/glossary.csv). In the list they sit
after ru, keeping the order by language code with ar last.

⚠ The legal text is never edited here. Change the Markdown in the app
repository (docs/legal/privacy-en.md, terms-en.md, review-ko/*-ko.md,
i18n-drafts/<lang>/*.md) and run this again. The home text lives in
tools/home/<lang>.json; ko is the original (docs/website/
SACKGRAM-소개문구-초안.docx part 2 in the app repository) and every other
language is its translation — change ko first, then the rest.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://sackgram.com/'

LANGS = ['en', 'ko', 'de', 'es', 'fr', 'id', 'it', 'ja', 'pt', 'ru', 'th', 'vi', 'zh', 'ar']
NAMES = {'en': 'English', 'ko': '한국어', 'de': 'Deutsch', 'es': 'Español', 'fr': 'Français',
         'id': 'Bahasa Indonesia', 'it': 'Italiano', 'ja': '日本語', 'pt': 'Português',
         'ru': 'Русский', 'th': 'ไทย', 'vi': 'Tiếng Việt', 'zh': '中文', 'ar': 'العربية'}
RTL = {'ar'}
# hreflang values: zh is Simplified, pt is Brazilian Portuguese (the app's).
HREFLANG = {'zh': 'zh-Hans', 'pt': 'pt-BR'}

# Header, footer and delete-account labels. Account/settings words are the
# app's own ARB strings (deleteAccountTitle, settingsTitle).
T = {
 'en': dict(home='Home', privacy='Privacy', terms='Terms', support='Support', company='Company',
            privacy_policy='Privacy Policy', terms_of_service='Terms of Service', delete_account='Delete account',
            contact='Contact', languages='Languages'),
 'ko': dict(home='홈', privacy='개인정보', terms='약관', support='지원', company='회사',
            privacy_policy='개인정보처리방침', terms_of_service='이용약관', delete_account='계정 삭제',
            contact='문의', languages='언어',
            del_title='SACKGRAM 계정 삭제', del_meta='SACKGRAM은 Sackgram Labs,&nbsp;Inc.가 개발합니다.',
            del_lede='SACKGRAM 계정을 삭제하는 방법과, 삭제되는 정보와 남는 정보, 그리고 남는 기간입니다. 아래 내용은 <a href="{privacy}">개인정보처리방침</a> 제6조와 제7조의 해당 문장을 그대로 옮긴 것입니다.',
            del_how='계정 삭제와 삭제 요청', del_deleted='바로 삭제되는 정보', del_kept='삭제 후에도 남는 정보와 기간',
            del_partial='계정을 유지하면서 일부 정보만 삭제하기',
            del_desc='SACKGRAM 계정을 삭제하는 방법(앱 안에서, 앱 없이)과 삭제·보존되는 정보. SACKGRAM은 Sackgram Labs, Inc.가 개발합니다.'),
 'de': dict(home='Start', privacy='Datenschutz', terms='Bedingungen', support='Support', company='Unternehmen',
            privacy_policy='Datenschutzrichtlinie', terms_of_service='Nutzungsbedingungen', delete_account='Konto löschen',
            contact='Kontakt', languages='Sprachen',
            del_title='SACKGRAM-Konto löschen', del_meta='SACKGRAM wird von Sackgram Labs,&nbsp;Inc. entwickelt.',
            del_lede='So löschen Sie Ihr SACKGRAM-Konto, was gelöscht wird und was wie lange erhalten bleibt. Der folgende Text ist der Wortlaut der entsprechenden Absätze aus Abschnitt 6 und 7 unserer <a href="{privacy}">Datenschutzrichtlinie</a>.',
            del_how='Konto löschen oder die Löschung beantragen', del_deleted='Sofort gelöscht', del_kept='Was nach der Löschung erhalten bleibt und wie lange',
            del_partial='Einzelne Daten löschen und das Konto behalten',
            del_desc='Wie Sie ein SACKGRAM-Konto löschen – in der App oder ohne App – und was gelöscht und was aufbewahrt wird. SACKGRAM wird von Sackgram Labs, Inc. entwickelt.'),
 'es': dict(home='Inicio', privacy='Privacidad', terms='Términos', support='Soporte', company='Empresa',
            privacy_policy='Política de Privacidad', terms_of_service='Términos del Servicio', delete_account='Eliminar cuenta',
            contact='Contacto', languages='Idiomas',
            del_title='Eliminar su cuenta de SACKGRAM', del_meta='SACKGRAM es desarrollado por Sackgram Labs,&nbsp;Inc.',
            del_lede='Cómo eliminar su cuenta de SACKGRAM, qué se elimina y qué se conserva y durante cuánto tiempo. El texto siguiente reproduce literalmente los apartados correspondientes de las secciones 6 y 7 de nuestra <a href="{privacy}">Política de Privacidad</a>.',
            del_how='Eliminar la cuenta o solicitar su eliminación', del_deleted='Se elimina de inmediato', del_kept='Qué se conserva tras la eliminación y durante cuánto tiempo',
            del_partial='Eliminar parte de sus datos y conservar la cuenta',
            del_desc='Cómo eliminar una cuenta de SACKGRAM, con o sin la app, y qué se elimina y qué se conserva. SACKGRAM es desarrollado por Sackgram Labs, Inc.'),
 'fr': dict(home='Accueil', privacy='Confidentialité', terms='Conditions', support='Assistance', company='Entreprise',
            privacy_policy='Politique de confidentialité', terms_of_service="Conditions d'utilisation", delete_account='Supprimer le compte',
            contact='Contact', languages='Langues',
            del_title='Supprimer votre compte SACKGRAM', del_meta='SACKGRAM est développé par Sackgram Labs,&nbsp;Inc.',
            del_lede='Comment supprimer votre compte SACKGRAM, ce qui est supprimé, et ce qui est conservé et pendant combien de temps. Le texte ci-dessous reprend mot pour mot les paragraphes correspondants des sections 6 et 7 de notre <a href="{privacy}">Politique de confidentialité</a>.',
            del_how='Supprimer le compte ou en demander la suppression', del_deleted='Supprimé immédiatement', del_kept='Ce qui est conservé après la suppression, et pendant combien de temps',
            del_partial='Supprimer une partie de vos données et garder votre compte',
            del_desc="Comment supprimer un compte SACKGRAM, avec ou sans l'application, et ce qui est supprimé ou conservé. SACKGRAM est développé par Sackgram Labs, Inc."),
 'id': dict(home='Beranda', privacy='Privasi', terms='Ketentuan', support='Dukungan', company='Perusahaan',
            privacy_policy='Kebijakan Privasi', terms_of_service='Syarat Layanan', delete_account='Hapus akun',
            contact='Kontak', languages='Bahasa',
            del_title='Hapus akun SACKGRAM Anda', del_meta='SACKGRAM dikembangkan oleh Sackgram Labs,&nbsp;Inc.',
            del_lede='Cara menghapus akun SACKGRAM Anda, apa yang dihapus, serta apa yang disimpan dan berapa lama. Teks di bawah ini dikutip apa adanya dari bagian terkait Pasal 6 dan 7 <a href="{privacy}">Kebijakan Privasi</a> kami.',
            del_how='Menghapus akun atau meminta penghapusan', del_deleted='Langsung dihapus', del_kept='Yang tetap disimpan setelah penghapusan, dan berapa lama',
            del_partial='Menghapus sebagian data dan tetap mempertahankan akun',
            del_desc='Cara menghapus akun SACKGRAM, dengan atau tanpa aplikasi, serta apa yang dihapus dan disimpan. SACKGRAM dikembangkan oleh Sackgram Labs, Inc.'),
 'it': dict(home='Home', privacy='Privacy', terms='Condizioni', support='Assistenza', company='Azienda',
            privacy_policy='Informativa sulla privacy', terms_of_service='Condizioni di servizio', delete_account="Elimina l'account",
            contact='Contatti', languages='Lingue',
            del_title='Eliminare il suo account SACKGRAM', del_meta='SACKGRAM è sviluppato da Sackgram Labs,&nbsp;Inc.',
            del_lede="Come eliminare il suo account SACKGRAM, che cosa viene eliminato e che cosa viene conservato e per quanto tempo. Il testo che segue riporta alla lettera i paragrafi corrispondenti delle sezioni 6 e 7 della nostra <a href=\"{privacy}\">Informativa sulla privacy</a>.",
            del_how="Eliminare l'account o chiederne l'eliminazione", del_deleted='Eliminato immediatamente', del_kept="Che cosa resta dopo l'eliminazione, e per quanto tempo",
            del_partial="Eliminare una parte dei dati e mantenere l'account",
            del_desc="Come eliminare un account SACKGRAM, con o senza l'app, e che cosa viene eliminato o conservato. SACKGRAM è sviluppato da Sackgram Labs, Inc."),
 'ja': dict(home='ホーム', privacy='プライバシー', terms='利用規約', support='サポート', company='会社情報',
            privacy_policy='プライバシーポリシー', terms_of_service='利用規約', delete_account='アカウントを削除',
            contact='お問い合わせ', languages='言語',
            del_title='SACKGRAMアカウントの削除', del_meta='SACKGRAMはSackgram Labs,&nbsp;Inc.が開発しています。',
            del_lede='SACKGRAMアカウントの削除方法と、削除される情報、残る情報とその期間です。以下は<a href="{privacy}">プライバシーポリシー</a>第6条・第7条の該当箇所をそのまま掲載したものです。',
            del_how='アカウントの削除と削除の依頼', del_deleted='すぐに削除される情報', del_kept='削除後も残る情報とその期間',
            del_partial='アカウントを残したまま一部の情報だけを削除する',
            del_desc='SACKGRAMアカウントの削除方法(アプリ内・アプリなし)と、削除・保存される情報。SACKGRAMはSackgram Labs, Inc.が開発しています。'),
 'pt': dict(home='Início', privacy='Privacidade', terms='Termos', support='Suporte', company='Empresa',
            privacy_policy='Política de Privacidade', terms_of_service='Termos de Serviço', delete_account='Excluir conta',
            contact='Contato', languages='Idiomas',
            del_title='Excluir sua conta do SACKGRAM', del_meta='O SACKGRAM é desenvolvido pela Sackgram Labs,&nbsp;Inc.',
            del_lede='Como excluir sua conta do SACKGRAM, o que é excluído e o que é mantido e por quanto tempo. O texto abaixo reproduz literalmente os trechos correspondentes das seções 6 e 7 da nossa <a href="{privacy}">Política de Privacidade</a>.',
            del_how='Excluir a conta ou pedir a exclusão', del_deleted='Excluído imediatamente', del_kept='O que é mantido após a exclusão, e por quanto tempo',
            del_partial='Excluir parte dos seus dados e manter a conta',
            del_desc='Como excluir uma conta do SACKGRAM, com ou sem o app, e o que é excluído e mantido. O SACKGRAM é desenvolvido pela Sackgram Labs, Inc.'),
 'ru': dict(home='Главная', privacy='Конфиденциальность', terms='Условия', support='Поддержка', company='Компания',
            privacy_policy='Политика конфиденциальности', terms_of_service='Условия обслуживания', delete_account='Удалить аккаунт',
            contact='Контакты', languages='Языки',
            del_title='Удаление аккаунта SACKGRAM', del_meta='SACKGRAM разрабатывает Sackgram Labs,&nbsp;Inc.',
            del_lede='Как удалить аккаунт SACKGRAM, что удаляется, а что сохраняется и как долго. Ниже дословно приведены соответствующие пункты разделов 6 и 7 нашей <a href="{privacy}">Политики конфиденциальности</a>.',
            del_how='Удаление аккаунта или запрос на удаление', del_deleted='Удаляется сразу', del_kept='Что сохраняется после удаления и как долго',
            del_partial='Удалить часть данных и сохранить аккаунт',
            del_desc='Как удалить аккаунт SACKGRAM — в приложении или без него — и что удаляется и сохраняется. SACKGRAM разрабатывает Sackgram Labs, Inc.'),
 'th': dict(home='หน้าแรก', privacy='ความเป็นส่วนตัว', terms='ข้อกำหนด', support='ช่วยเหลือ', company='บริษัท',
            privacy_policy='นโยบายความเป็นส่วนตัว', terms_of_service='ข้อกำหนดการให้บริการ', delete_account='ลบบัญชี',
            contact='ติดต่อ', languages='ภาษา',
            del_title='ลบบัญชี SACKGRAM ของคุณ', del_meta='SACKGRAM พัฒนาโดย Sackgram Labs,&nbsp;Inc.',
            del_lede='วิธีลบบัญชี SACKGRAM ของคุณ ข้อมูลใดถูกลบ และข้อมูลใดยังคงอยู่และเก็บไว้นานเท่าใด ข้อความด้านล่างยกมาจากข้อที่เกี่ยวข้องในหมวด 6 และหมวด 7 ของ<a href="{privacy}">นโยบายความเป็นส่วนตัว</a>ของเราตามต้นฉบับ',
            del_how='การลบบัญชีและการขอให้ลบ', del_deleted='ข้อมูลที่ถูกลบทันที', del_kept='ข้อมูลที่ยังคงอยู่หลังการลบและระยะเวลา',
            del_partial='ลบข้อมูลบางส่วนโดยยังคงบัญชีไว้',
            del_desc='วิธีลบบัญชี SACKGRAM ทั้งในแอปและโดยไม่ใช้แอป และข้อมูลที่ถูกลบหรือเก็บไว้ SACKGRAM พัฒนาโดย Sackgram Labs, Inc.'),
 'vi': dict(home='Trang chủ', privacy='Quyền riêng tư', terms='Điều khoản', support='Hỗ trợ', company='Công ty',
            privacy_policy='Chính sách quyền riêng tư', terms_of_service='Điều khoản dịch vụ', delete_account='Xóa tài khoản',
            contact='Liên hệ', languages='Ngôn ngữ',
            del_title='Xóa tài khoản SACKGRAM của bạn', del_meta='SACKGRAM do Sackgram Labs,&nbsp;Inc. phát triển.',
            del_lede='Cách xóa tài khoản SACKGRAM của bạn, thông tin nào bị xóa, thông tin nào được giữ lại và trong bao lâu. Nội dung dưới đây được trích nguyên văn từ các khoản tương ứng trong Điều 6 và Điều 7 của <a href="{privacy}">Chính sách quyền riêng tư</a> của chúng tôi.',
            del_how='Xóa tài khoản hoặc yêu cầu xóa', del_deleted='Thông tin bị xóa ngay', del_kept='Thông tin được giữ lại sau khi xóa và thời hạn',
            del_partial='Xóa một phần dữ liệu và giữ lại tài khoản',
            del_desc='Cách xóa tài khoản SACKGRAM, trong ứng dụng hoặc không cần ứng dụng, và thông tin nào bị xóa hay được giữ lại. SACKGRAM do Sackgram Labs, Inc. phát triển.'),
 'zh': dict(home='首页', privacy='隐私', terms='条款', support='支持', company='公司',
            privacy_policy='隐私政策', terms_of_service='服务条款', delete_account='删除账号',
            contact='联系', languages='语言',
            del_title='删除你的 SACKGRAM 账号', del_meta='SACKGRAM 由 Sackgram Labs,&nbsp;Inc. 开发。',
            del_lede='如何删除你的 SACKGRAM 账号,哪些信息会被删除,哪些信息会保留以及保留多久。以下内容原文摘自我们的<a href="{privacy}">隐私政策</a>第6条和第7条的相关条款。',
            del_how='删除账号或申请删除', del_deleted='立即删除的信息', del_kept='删除后保留的信息及保留期限',
            del_partial='保留账号,仅删除部分信息',
            del_desc='如何删除 SACKGRAM 账号(在应用内或不使用应用),以及哪些信息会被删除或保留。SACKGRAM 由 Sackgram Labs, Inc. 开发。'),
 'ar': dict(home='الرئيسية', privacy='الخصوصية', terms='الشروط', support='الدعم', company='الشركة',
            privacy_policy='سياسة الخصوصية', terms_of_service='شروط الخدمة', delete_account='حذف الحساب',
            contact='التواصل', languages='اللغات',
            del_title='حذف حسابك في SACKGRAM', del_meta='تطوّر SACKGRAM شركةُ Sackgram Labs,&nbsp;Inc.',
            del_lede='كيفية حذف حسابك في SACKGRAM، وما الذي يُحذف، وما الذي يُحتفظ به ولأي مدة. النص التالي منقول حرفيًا من البنود ذات الصلة في القسمين 6 و7 من <a href="{privacy}">سياسة الخصوصية</a>.',
            del_how='حذف الحساب أو طلب حذفه', del_deleted='ما يُحذف فورًا', del_kept='ما يُحتفظ به بعد الحذف ومدته',
            del_partial='حذف جزء من بياناتك مع الإبقاء على الحساب',
            del_desc='كيفية حذف حساب SACKGRAM، من داخل التطبيق أو من دونه، وما الذي يُحذف وما الذي يُحتفظ به. تطوّر SACKGRAM شركةُ Sackgram Labs, Inc.'),
}

LEGAL_DESC = {
 'privacy': {'en': 'How Sackgram Labs, Inc. handles information in the SACKGRAM app.'},
 'terms': {'en': 'The terms that apply when you use the SACKGRAM app, provided by Sackgram Labs, Inc.'},
}


def esc(t):
    return html.escape(t, quote=False)


# ---------- Markdown (the app's legal sources) ----------

def inline(t):
    t = esc(t).replace('"', '"')
    t = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
    # A bare https URL (the privacy policy's Prighter Trust Center) becomes a
    # link here; the app shows the same line as plain text.
    t = re.sub(r'(?<!["=>/\w])(https://[^\s<]+?)(?=[.,;)]?(?:\s|$|<))',
               r'<a href="\1">\1</a>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
    t = re.sub(r'(?<![\w.@/:">])([A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)',
               r'<a href="mailto:\1">\1</a>', t)
    return t


def render_list(items):
    def rec(level, i):
        s = '<ul>'
        while i < len(items) and items[i][0] >= level:
            ind, txt = items[i]
            if ind > level:
                break
            s += '<li>' + inline(txt)
            i += 1
            if i < len(items) and items[i][0] > level:
                sub, i = rec(items[i][0], i)
                s += sub
            s += '</li>'
        return s + '</ul>', i
    return rec(items[0][0], 0)[0]


LIST_ITEM = re.compile(r'^(\s*)[-*] (.*)$')


def blocks(lines, base):
    """Renders Markdown lines (no title, no date line) to HTML blocks."""
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1
            continue
        m = re.match(r'^(#{2,6}) (.*)$', l)
        if m:
            lv = len(m.group(1)) - base + 2
            out.append(f'<h{lv}>{inline(m.group(2).strip())}</h{lv}>')
            i += 1
            continue
        if LIST_ITEM.match(l):
            items = []
            while i < len(lines) and LIST_ITEM.match(lines[i]):
                m = LIST_ITEM.match(lines[i])
                items.append((len(m.group(1)), m.group(2)))
                i += 1
            out.append(render_list(items))
            continue
        if l.strip().startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            head, body = rows[0], rows[2:]
            t = ('<div class="table-scroll"><table>\n<thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head)
                 + '</tr></thead>\n<tbody>\n'
                 + '\n'.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body)
                 + '\n</tbody></table></div>')
            out.append(t)
            continue
        if l.startswith('#'):
            raise SystemExit('unhandled line: ' + l)
        para = []
        while (i < len(lines) and lines[i].strip() and not lines[i].startswith('#')
               and not lines[i].strip().startswith('|') and not LIST_ITEM.match(lines[i])):
            para.append(lines[i].strip())
            i += 1
        out.append('<p>' + inline(' '.join(para)) + '</p>')
    return out


def parse_legal(md, lang):
    lines = md.split('\n')
    title = next(l[2:].strip() for l in lines if l.startswith('# '))
    if lang == 'en':
        title = re.sub(r'^SACKGRAM ', '', title)
    meta_i = next(i for i, l in enumerate(lines[:8]) if ('·' in l or '・' in l) and not l.startswith('#'))
    meta = lines[meta_i].strip().replace('**', '')
    body_lines = [l for i, l in enumerate(lines) if not l.startswith('# ') and i != meta_i]
    base = min(len(re.match(r'^(#+)', l).group(1)) for l in body_lines if re.match(r'^#{2,6} ', l))
    return title, meta, blocks(body_lines, base)


def legal_source(app, lang, doc):
    if lang == 'en':
        return os.path.join(app, 'docs/legal', f'{doc}-en.md')
    if lang == 'ko':
        return os.path.join(app, 'docs/legal/review-ko', f'{doc}-ko.md')
    return os.path.join(app, 'docs/legal/i18n-drafts', lang, f'{doc}.md')


def paragraphs_by_number(md):
    """{'6-8': [lines…]} — each numbered paragraph with everything up to the next."""
    out, cur = {}, None
    for l in md.split('\n'):
        m = re.match(r'^\*\*(\d{1,2}-\d{1,2})\b', l)
        if m:
            cur = m.group(1)
            out[cur] = [l]
        elif l.startswith('#'):
            cur = None
        elif cur:
            out[cur].append(l)
    return out


# ---------- page shell ----------

def page_path(lang, page):
    """Site-relative directory of a page: '' / 'privacy/' / 'ko/' / 'ko/privacy/'."""
    return ('' if lang == 'en' else f'{lang}/') + (f'{page}/' if page else '')


def rel(from_dir, to_dir):
    depth = from_dir.count('/')
    up = '../' * depth
    target = up + to_dir
    return target if target else './'


def lang_list(cur_dir, cur_lang, targets, tl):
    """targets: {lang: site-relative dir}."""
    items = []
    for l in LANGS:
        attrs = f' hreflang="{HREFLANG.get(l, l)}" lang="{l}"'
        if l in RTL:
            attrs += ' dir="rtl"'
        if l == cur_lang:
            attrs += ' aria-current="page"'
        items.append(f'<li><a href="{rel(cur_dir, targets[l])}"{attrs}>{NAMES[l]}</a></li>')
    return (f'        <nav class="lang-list" aria-label="{tl["languages"]}">\n          <ul>\n          '
            + '\n          '.join(items) + '\n          </ul>\n        </nav>\n')


def header(cur_dir, lang, current):
    tl = T[lang]
    home, priv, terms = page_path(lang, ''), page_path(lang, 'privacy'), page_path(lang, 'terms')
    nav = [('home', home), ('privacy', priv), ('terms', terms), ('support', 'support/'), ('company', 'company/')]
    lis = []
    for key, d in nav:
        cur = ' aria-current="page"' if key == current else ''
        lis.append(f'<li><a href="{rel(cur_dir, d)}"{cur}>{tl[key]}</a></li>')
    return ('    <header class="site-header">\n      <div class="wrap">\n'
            f'        <a class="brand" href="{rel(cur_dir, home)}">SACK<span>GRAM</span></a>\n'
            f'        <nav aria-label="Main">\n          <ul>\n          ' + '\n          '.join(lis)
            + '\n          </ul>\n        </nav>\n')


def footer(cur_dir, lang):
    tl = T[lang]
    links = [(tl['privacy_policy'], page_path(lang, 'privacy')), (tl['terms_of_service'], page_path(lang, 'terms')),
             (tl['support'], 'support/'), (tl['delete_account'], page_path(lang, 'delete-account')),
             (tl['company'], 'company/')]
    lis = '\n'.join(f'          <li><a href="{rel(cur_dir, d)}">{t}</a></li>' for t, d in links)
    return ('    <footer class="site-footer">\n      <div class="wrap">\n        <ul>\n' + lis + '\n        </ul>\n'
            '        <p>&copy; 2026 Sackgram Labs, Inc. All rights reserved.<br>\n'
            f'        {tl["contact"]}: <a href="mailto:info@sackgram.com">info@sackgram.com</a> · '
            '<a href="https://www.youtube.com/@SACKGRAM" rel="noopener">YouTube</a></p>\n'
            '      </div>\n    </footer>\n')


def alternates(page):
    out = []
    for l in LANGS:
        out.append(f'    <link rel="alternate" hreflang="{HREFLANG.get(l, l)}" href="{SITE}{page_path(l, page)}">')
    out.append(f'    <link rel="alternate" hreflang="x-default" href="{SITE}{page_path("en", page)}">')
    return '\n'.join(out) + '\n'


def write_page(lang, page, title, description, current, main_html, hero='', head_extra='', tail_html='',
               html_attrs='', css=''):
    d = page_path(lang, page)
    dir_attr = ' dir="rtl"' if lang in RTL else ''
    targets = {l: page_path(l, page) for l in LANGS}
    s = ('<!DOCTYPE html>\n'
         f'<html lang="{HREFLANG.get(lang, lang)}"{dir_attr}{html_attrs}>\n  <head>\n'
         '    <meta charset="utf-8">\n'
         + head_extra +
         '    <meta name="viewport" content="width=device-width, initial-scale=1">\n'
         f'    <title>{title}</title>\n'
         f'    <meta name="description" content="{html.escape(description)}">\n'
         '    <meta name="theme-color" content="#FFA6CA">\n'
         f'    <link rel="stylesheet" href="{rel(d, "")}style.css">\n'
         + (f'    <link rel="stylesheet" href="{rel(d, "")}{css}">\n' if css else '')
         + alternates(page) +
         '  </head>\n  <body>\n'
         + header(d, lang, current) + lang_list(d, lang, targets, T[lang]) +
         '      </div>\n    </header>\n'
         + hero +
         '    <main>\n      <div class="wrap">\n' + main_html + '      </div>\n    </main>\n'
         + footer(d, lang) + tail_html + '  </body>\n</html>\n')
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    with open(os.path.join(ROOT, d, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(s)


# ---------- the four page kinds ----------

HOME_NOTE = ('        <!-- Generated by tools/build_pages.py from tools/home/{lang}.json. The Korean\n'
             '             (/ko/) is the original: Sackgram-app docs/website/\n'
             '             SACKGRAM-소개문구-초안.docx, part 2, approved by Eric on 2026-10-05.\n'
             '             Every other language is its translation; all fourteen must say the\n'
             '             same thing. Terms follow each language\'s app strings (ARB). -->\n')


def build_home(lang):
    d = json.load(open(os.path.join(ROOT, 'tools/home', f'{lang}.json'), encoding='utf-8'))
    # ADDED 2026-12-30 (Eric): a home written as a whole page (hero + main)
    # instead of the shared arrangement below. Only en.json has one so far; the
    # other languages keep the earlier home until theirs is translated.
    if d.get('page_file'):
        get_app = get_app_block(lang, page_path(lang, ''), PLAY_URL).strip()
        i = get_app.index('<div class="get-app-badges">')
        badges = re.sub(r' id="[a-z-]+"', '', get_app[i:get_app.index('</div>', i) + 6])
        text = open(os.path.join(ROOT, 'tools/home', d['page_file']), encoding='utf-8').read()
        for key, value in (('badges', badges), ('get_app', get_app),
                           ('shorts', (one_video(lang, d['one_video']) if d.get('one_video')
                                       else shorts_strip(lang, d.get('shorts_skip', ()), wide=True)).strip())):
            text = text.split('<!-- hero -->\n', 1)[-1].replace('{{' + key + '}}', value)
        hero, main = text.split('<!-- main -->\n')
        write_page(lang, '', d['title'], d['description'], 'home', main, hero, css='nubi.css?v=4')  # raise v when nubi.css changes: browsers keep the old file for a while
        return
    # ADDED 2026-10-09 (Eric): the download block sits beside the title and
    # description on every language's home, in the same place.
    hero = ('    <div class="hero">\n      <div class="wrap hero-row">\n'
            f'        <div class="hero-text">\n        <h1>{d["hero_h1"].replace("SACKGRAM", "SACK<span class=\"gram\">GRAM</span>", 1)}</h1>\n        <p>{d["hero_p"]}</p>\n        </div>\n'
            + get_app_block(lang, page_path(lang, ''), PLAY_URL) +
            '      </div>\n    </div>\n')
    # ADDED 2026-12-07 (Eric, new home copy): an optional quiet band between
    # the hero and the page (the .why style), and `"media": false` leaves the
    # intro video and the short-video strip out. Only en.json uses either;
    # every other language builds exactly as before.
    if d.get('band_html'):
        hero += ('    <section class="why">\n      <div class="wrap">\n        '
                 + d['band_html'].strip() + '\n      </div>\n    </section>\n')
    body = d['body_html']
    if lang == 'en':
        # The English home sits at the root; the translations one level down.
        body = body.replace('href="../', 'href="')
    # `demo_video` (2026-12-07, Eric): a YouTube video in the intro video's
    # place, as a local thumbnail plus a plain link (no embed, same reason as
    # the shorts). Only en.json has one; the old intro video describes the
    # welcome coupon, which is switched off.
    first = demo_card(lang, d['demo_video'], d.get('video_lang_note')) if d.get('demo_video') else intro_video(lang, d)
    media = (first + shorts_strip(lang, d.get('shorts_skip', ()), wide=bool(d.get('demo_video')))) if d.get('media', True) else ''
    main = HOME_NOTE.format(lang=lang) + media + '        ' + body.strip() + '\n'
    write_page(lang, '', d['title'], d['description'], 'home', main, hero)


# ADDED 2026-11-18 (Eric, plan A): the Everplace introduction video, first in
# every language's home, played from this site (no YouTube or other embed, so
# no third-party request and no tracking cookie). English audio with English
# captions; the other thirteen say so in one line. No autoplay; preload
# "metadata" fetches only the header until the reader presses play.
# video_notice (optional) is a line under the video. Its "coming December
# 2026" sentence was taken out 2026-11-30 when 1.0.5 shipped; with no
# video_notice the line is left out.
VIDEO_DIR = 'assets/video/'


# ADDED 2026-11-30 (Eric): short videos from the SACKGRAM YouTube channel under
# the intro video, and the channel in every footer. Each card is a local
# thumbnail plus a plain link, never an embedded player: an embed would let
# YouTube set cookies and log the visit before anyone presses play, and this
# site loads nothing from third parties (same reason as the intro video).
# A third card (the 1.0.5 Everplace flow short) is added when it is published.
YOUTUBE_CHANNEL = 'https://www.youtube.com/@SACKGRAM'
SHORTS = [('number', 'https://www.youtube.com/shorts/kEthEoRATiw'),
          ('scam', 'https://www.youtube.com/shorts/30nUT9weloU'),
          ('club', 'https://www.youtube.com/shorts/z1oazZ3jeto'),
          ('voice', 'https://www.youtube.com/shorts/Ibu2urjRuF8'),
          ('chain', 'https://www.youtube.com/shorts/BawRICaCQnc')]
# Five cards (Eric, 2026-11-30): one row of five on a wide screen, a sideways
# scrolling row on a phone. Chain Evaporation is not shipped, so its caption
# says "coming 2027, patent pending" in every language; the feature name stays
# English everywhere (2026-12-07, Eric).
SHORTS_MORE = {
    'en': ('Start a club. Share one link. Everyone\'s in.', 'A few seconds of your voice can be enough to clone it.', 'Words you can take back. Chain Evaporation, coming 2027. Patent pending.'),
    'ko': ('모임을 만들고, 링크 하나로 모두 함께.', '몇 초의 목소리만으로도 복제될 수 있습니다.', '되돌릴 수 있는 말. Chain Evaporation, 2027년 출시 예정. 특허 출원 중.'),
    'de': ('Gruppe gründen, einen Link teilen – alle sind dabei.', 'Schon wenige Sekunden Ihrer Stimme können zum Klonen reichen.', 'Worte, die Sie zurücknehmen können. Chain Evaporation, kommt 2027. Patent angemeldet.'),
    'es': ('Cree un club. Comparta un enlace. Todos dentro.', 'Unos segundos de su voz pueden bastar para clonarla.', 'Palabras que puede retirar. Chain Evaporation, llega en 2027. Patente en trámite.'),
    'fr': ('Créez un club. Partagez un lien. Tout le monde est là.', 'Quelques secondes de votre voix peuvent suffire à la cloner.', 'Des mots que vous pouvez reprendre. Chain Evaporation, en 2027. Brevet en cours.'),
    'id': ('Buat klub. Bagikan satu tautan. Semua ikut.', 'Beberapa detik suara Anda bisa cukup untuk mengkloningnya.', 'Kata-kata yang bisa Anda tarik kembali. Chain Evaporation, hadir 2027. Paten sedang diajukan.'),
    'it': ('Crei un club. Condivida un link. Tutti dentro.', 'Pochi secondi della sua voce possono bastare per clonarla.', 'Parole che si possono riprendere. Chain Evaporation, in arrivo nel 2027. Brevetto in corso.'),
    'ja': ('クラブを作って、リンクひとつで全員参加。', '数秒の声だけでも、声は複製されることがあります。', '取り消せる言葉。Chain Evaporation、2027年公開予定。特許出願中。'),
    'pt': ('Crie um clube. Compartilhe um link. Todos dentro.', 'Alguns segundos da sua voz podem bastar para cloná-la.', 'Palavras que você pode retirar. Chain Evaporation, chega em 2027. Patente pendente.'),
    'ru': ('Создайте клуб. Одна ссылка — и все внутри.', 'Нескольких секунд вашего голоса может хватить, чтобы его клонировать.', 'Слова, которые можно забрать назад. Chain Evaporation — в 2027 году. Патент заявлен.'),
    'th': ('สร้างคลับ แชร์ลิงก์เดียว ทุกคนเข้าร่วม', 'เสียงของคุณเพียงไม่กี่วินาทีก็อาจพอให้ถูกโคลนได้', 'คำพูดที่ถอนคืนได้ Chain Evaporation มาในปี 2027 อยู่ระหว่างยื่นจดสิทธิบัตร'),
    'vi': ('Lập câu lạc bộ. Chia sẻ một liên kết. Mọi người cùng vào.', 'Chỉ vài giây giọng nói cũng có thể đủ để bị nhân bản.', 'Những lời có thể rút lại. Chain Evaporation, ra mắt năm 2027. Đang chờ cấp bằng sáng chế.'),
    'zh': ('建个俱乐部，分享一个链接，大家都进来。', '短短几秒的声音就可能足以被克隆。', '可以收回的话。Chain Evaporation，2027 年推出。专利申请中。'),
    'ar': ('أنشئ ناديًا. شارك رابطًا واحدًا. والجميع معك.', 'قد تكفي ثوانٍ قليلة من صوتك لاستنساخه.', 'كلمات يمكنك استرجاعها. Chain Evaporation، قادمة في 2027. براءة اختراع قيد الطلب.'),
}
SHORTS_T = {
    'en': ('Short videos', 'Someone asks for your number. Do this instead.', 'Scammers pretend to be someone you trust.', 'More on our YouTube channel', 'Videos open on YouTube.'),
    'ko': ('짧은 영상', '누가 전화번호를 물으면, 이렇게 하세요.', '사기범은 믿을 만한 사람인 척합니다.', 'YouTube 채널에서 더 보기', '영상은 YouTube에서 열립니다.'),
    'de': ('Kurze Videos', 'Jemand fragt nach Ihrer Nummer? Machen Sie es so.', 'Betrüger geben sich als jemand aus, dem Sie vertrauen.', 'Mehr auf unserem YouTube-Kanal', 'Die Videos öffnen sich auf YouTube.'),
    'es': ('Videos cortos', '¿Le piden su número? Haga esto.', 'Los estafadores se hacen pasar por alguien de confianza.', 'Más en nuestro canal de YouTube', 'Los videos se abren en YouTube.'),
    'fr': ('Courtes vidéos', 'On vous demande votre numéro ? Faites plutôt ceci.', 'Les escrocs se font passer pour quelqu\'un de confiance.', 'Plus sur notre chaîne YouTube', 'Les vidéos s\'ouvrent sur YouTube.'),
    'id': ('Video pendek', 'Ada yang minta nomor Anda? Lakukan ini.', 'Penipu berpura-pura menjadi orang yang Anda percaya.', 'Lihat lainnya di kanal YouTube kami', 'Video dibuka di YouTube.'),
    'it': ('Video brevi', 'Qualcuno le chiede il numero? Faccia così.', 'I truffatori si fingono qualcuno di cui si fida.', 'Altro sul nostro canale YouTube', 'I video si aprono su YouTube.'),
    'ja': ('ショート動画', '電話番号を聞かれたら、こうしましょう。', '詐欺師は信頼できる人になりすまします。', 'YouTube チャンネルでもっと見る', '動画は YouTube で開きます。'),
    'pt': ('Vídeos curtos', 'Pediram seu número? Faça isto.', 'Golpistas fingem ser alguém de confiança.', 'Mais no nosso canal do YouTube', 'Os vídeos abrem no YouTube.'),
    'ru': ('Короткие видео', 'У вас просят номер? Сделайте так.', 'Мошенники выдают себя за тех, кому вы доверяете.', 'Больше на нашем YouTube-канале', 'Видео открываются на YouTube.'),
    'th': ('วิดีโอสั้น', 'มีคนขอเบอร์โทรของคุณ? ทำแบบนี้แทน', 'มิจฉาชีพแอบอ้างเป็นคนที่คุณไว้ใจ', 'ดูเพิ่มเติมในช่อง YouTube ของเรา', 'วิดีโอจะเปิดบน YouTube'),
    'vi': ('Video ngắn', 'Có người xin số điện thoại của bạn? Hãy làm thế này.', 'Kẻ lừa đảo giả làm người bạn tin tưởng.', 'Xem thêm trên kênh YouTube của chúng tôi', 'Video sẽ mở trên YouTube.'),
    'zh': ('短视频', '有人问你要电话号码？这样做。', '骗子会冒充你信任的人。', '在我们的 YouTube 频道观看更多', '视频将在 YouTube 打开。'),
    'ar': ('مقاطع قصيرة', 'هل طلب أحدهم رقمك؟ افعل هذا بدلًا من ذلك.', 'يتظاهر المحتالون بأنهم أشخاص تثق بهم.', 'المزيد على قناتنا في YouTube', 'تُفتح المقاطع على YouTube.'),
}


def shorts_strip(lang, skip=(), wide=False):
    # `skip` (2026-12-07, Eric): cards left out of one language's home because
    # their caption no longer matches that home's copy (en.json "shorts_skip").
    h, t1, t2, more, note = SHORTS_T[lang]
    base = rel(page_path(lang, ''), '') + 'assets/shorts/'
    cards = ''.join(
        f'            <li><a href="{url}" rel="noopener"><img src="{base}{key}.jpg" width="360" height="640" loading="lazy" alt="">'
        f'<span>{esc(title)}</span></a></li>\n'
        for (key, url), title in zip(SHORTS, (t1, t2) + SHORTS_MORE[lang]) if key not in skip)
    cls = 'shorts media-wide' if wide else 'shorts'
    return (f'        <section class="{cls}" aria-labelledby="shorts-h">\n'
            f'          <h2 id="shorts-h">{esc(h)}</h2>\n'
            '          <ul>\n' + cards + '          </ul>\n'
            f'          <p><a href="{YOUTUBE_CHANNEL}" rel="noopener">{esc(more)}</a> · {esc(note)}</p>\n'
            '        </section>\n\n')


def one_video(lang, v):
    # ADDED 2026-12-31 (Eric): one video in place of the row of short ones, for
    # the English home. A picture and a plain link, never an embed (see above).
    more, note = SHORTS_T[lang][3:]
    img = rel(page_path(lang, ''), '') + v['thumb']
    return ('        <section class="nb-video" aria-labelledby="video-h">\n'
            f'          <a href="{html.escape(v["url"])}" rel="noopener" tabindex="-1" aria-hidden="true"><img src="{img}" width="540" height="960" loading="lazy" alt=""></a>\n'
            f'          <div><h2 id="video-h">{esc(v["h"])}</h2>\n'
            f'          <p>{esc(v["p"])}</p>\n'
            f'          <p><a href="{html.escape(v["url"])}" rel="noopener">{esc(v["link"])}</a></p>\n'
            f'          <p class="nb-video-note">{esc(v["note"])} <a href="{YOUTUBE_CHANNEL}" rel="noopener">{esc(more)}</a> · {esc(note)}</p></div>\n'
            '        </section>\n\n')


def demo_card(lang, v, note=None):
    # `note` is the home's video_lang_note ("the video is in English"),
    # shown under the demo in the 13 other languages (2026-12-07).
    img = rel(page_path(lang, ''), '') + v['thumb']
    note = f'<p class="video-lang">{esc(note)}</p>' if note else ''
    return ('        <figure class="intro-video demo-video media-wide">\n'
            f'          <a href="{html.escape(v["url"])}" rel="noopener"><img src="{img}" width="360" height="640" alt=""></a>\n'
            f'          <figcaption><p><a href="{html.escape(v["url"])}" rel="noopener">{esc(v["caption"])}</a></p>{note}</figcaption>\n'
            '        </figure>\n\n')


def intro_video(lang, d):
    v = rel(page_path(lang, ''), '') + VIDEO_DIR
    note = (f'          <p class="video-lang">{esc(d["video_lang_note"])}</p>\n'
            if d.get('video_lang_note') else '')
    return ('        <figure class="intro-video">\n'
            f'          <video controls playsinline preload="metadata" width="1920" height="1080" lang="en"\n'
            f'                 poster="{v}everplace-intro-poster.jpg">\n'
            f'            <source src="{v}everplace-intro.mp4" type="video/mp4">\n'
            f'            <track kind="captions" src="{v}everplace-intro.en.vtt" srclang="en" label="English">\n'
            '          </video>\n'
            '          <figcaption>\n' + note +
            (f'          <p>{esc(d["video_notice"])}</p>\n' if d.get('video_notice') else '') +
            '          </figcaption>\n'
            '        </figure>\n\n')


def build_legal(app, lang, doc):
    md = open(legal_source(app, lang, doc), encoding='utf-8').read()
    title, meta, body = parse_legal(md, lang)
    src = os.path.relpath(legal_source(app, lang, doc), app)
    main = (f'        <!-- Generated by tools/build_pages.py from Sackgram-app main ({src}) by converting the Markdown verbatim. Edit the source document in the app repository, not this file. -->\n'
            f'        <h1>{inline(title)}</h1>\n        <p class="meta">{inline(meta)}</p>\n' + '\n'.join(body) + '\n')
    tl = T[lang]
    page_title = f'{inline(title)} — SACKGRAM' if lang == 'en' else inline(title)
    desc = LEGAL_DESC[doc].get(lang) or (tl['privacy_policy'] if doc == 'privacy' else tl['terms_of_service']) + ' — SACKGRAM'
    write_page(lang, doc, page_title, desc, 'privacy' if doc == 'privacy' else 'terms', main)


def build_delete_translated(app, lang):
    md = open(legal_source(app, lang, 'privacy'), encoding='utf-8').read()
    P = paragraphs_by_number(md)
    tl = T[lang]
    priv = rel(page_path(lang, 'delete-account'), page_path(lang, 'privacy'))

    def render(*nums):
        out = []
        for n in nums:
            out += blocks(P[n], 2)
        return '\n'.join(out) + '\n'

    main = (f'        <!-- Required by Google Play\'s account deletion policy. Generated by tools/build_pages.py: the\n'
            f'             headings are this page\'s own; every paragraph under them is the {lang} Privacy Policy\'s\n'
            f'             own text (7-2, 7-3, 6-8, 6-9, 6-10, 6-1, 6-2, 6-3), quoted verbatim from\n'
            f'             {os.path.relpath(legal_source(app, lang, "privacy"), app)}. Change the policy first. -->\n'
            f'        <h1>{tl["del_title"]}</h1>\n        <p class="meta">{tl["del_meta"]}</p>\n'
            f'        <p class="lede">{tl["del_lede"].format(privacy=priv)}</p>\n\n'
            f'        <h2>{tl["del_how"]}</h2>\n' + render('7-2', '7-3') +
            f'\n        <h2>{tl["del_deleted"]}</h2>\n' + render('6-8') +
            f'\n        <h2>{tl["del_kept"]}</h2>\n' + render('6-9', '6-10') +
            f'\n        <h2>{tl["del_partial"]}</h2>\n' + render('6-1', '6-2', '6-3'))
    write_page(lang, 'delete-account', f'{tl["del_title"]} — SACKGRAM', tl['del_desc'], None, main)


def rewrap_english_delete():
    """The English delete page is hand-written (Play links to it); only its
    header and footer are regenerated."""
    p = os.path.join(ROOT, 'delete-account/index.html')
    s = open(p, encoding='utf-8').read()
    title = re.search(r'<title>(.*?)</title>', s).group(1)
    desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', s).group(1))
    main = re.search(r'    <main>\n      <div class="wrap">\n(.*?)      </div>\n    </main>\n', s, re.S).group(1)
    write_page('en', 'delete-account', title, desc, None, main)


def add_list_to_english_only(path):
    """support/, company/, i/, 404.html exist in English only: the list links
    each language's home. Inserted (or replaced) right after the main nav."""
    p = os.path.join(ROOT, path)
    s = open(p, encoding='utf-8').read()
    d = os.path.dirname(path) + '/' if os.path.dirname(path) else ''
    if path == '404.html':
        d = ''
    s = re.sub(r'        <nav class="lang-list".*?</nav>\n', '', s, flags=re.S)
    targets = {l: page_path(l, '') for l in LANGS}
    block = lang_list(d, 'en', targets, T['en'])
    s, n = re.subn(r'(        <nav aria-label="Main">.*?</nav>\n)', lambda m: m.group(1) + block, s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit('no main nav in ' + path)
    open(p, 'w', encoding='utf-8').write(s)



# ---------- /download (link track PR 6, prepared 2026-10-07; merge on launch day) ----------

# A channel path tags the two STORE links and nothing else, so each store's
# own report can count visits and installs per channel:
#   Google Play: referrer=utm_source=<channel>[&utm_campaign=<campaign>]
#     -> Play Console, store listing acquisition, UTM-tagged.
#   App Store:   pt=<provider token>&ct=<channel>[-<campaign>]&mt=8
#     -> App Store Connect, App Analytics, Campaigns.
# Nothing is stored or measured on our side: these are static pages with no
# request of their own (CSP connect-src 'none'), and the tag is the same for
# everybody who opens the page (Eric 2026-11-26, "B 1안").
# Add a channel by adding it here and rebuilding; the value is its
# utm_campaign / ct suffix, or None for none.
#
# ⚠ THE QR CODE NEVER CARRIES ONE (2026-10-09, Eric): it points at the plain
# https://sackgram.com/download on every page, channel pages included. A
# video's end-frame QR is a different thing: from 2026-11-26 new videos point
# it at /download/shorts/ (the seven published shorts keep /download).
DOWNLOAD_CHANNELS = {
    'kakao': None,
    'instagram': None,
    'youtube': None,
    'x': None,
    'shorts': None,   # added 2026-11-26: the end-frame QR of new videos
    'tiktok': None,   # added 2026-11-26
}
PLAY_URL = 'https://play.google.com/store/apps/details?id=com.sackgram.labs'

# App Store Connect's provider token for campaign links (App Analytics ->
# Campaigns -> campaign link generator). Not a secret: it is in every
# campaign link Apple makes. ⚠ PLACEHOLDER until Eric supplies it — the
# build refuses to write channel pages with it (see build_download).
APP_STORE_PROVIDER_TOKEN = 'PROVIDER_TOKEN_PLACEHOLDER'
APP_STORE_ID = '6822281667'

# ⚠ THE ONE LINE TO CHANGE WHEN THE iPHONE APP IS IN THE APP STORE.
# None: an iPhone sees "the iPhone version is in preparation" and no QR.
# A URL (https://apps.apple.com/app/id…): an iPhone is sent there, the way an
# Android phone is sent to Google Play, and the note becomes a link to it.
# It also drives the fourteen /i/ invite pages (build_invite): None shows "the
# App Store version is in preparation", a URL shows a "Download on the App
# Store" button there — never a redirect, the invite page has to stay readable.
# Rebuild after changing it (`python3 tools/build_pages.py /path/to/Sackgram-app`,
# or `--stores` for /i/ and /download alone); the scripts are the same either way.
APP_STORE_URL = 'https://apps.apple.com/app/id6822281667'

# Android -> Google Play; iPhone/iPad -> the App Store link if the page has
# one, otherwise the page marks itself `is-ios` (the stylesheet then hides the
# QR and the Play badge, which an iPhone cannot use); everything else stays on
# the page. It reads the links from the page, so it is byte-identical on every
# page and one CSP hash covers all of them. iPadOS reports itself as a Mac,
# hence the touch-point test.
DOWNLOAD_SCRIPT = ("(function(){var d=document,a=d.getElementById('play-link'),"
                   "i=d.getElementById('appstore-link'),u=navigator.userAgent,"
                   "ios=/iPhone|iPad|iPod/i.test(u)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);"
                   "if(a&&/Android/i.test(u)){location.replace(a.href);}"
                   "else if(ios){if(i){location.replace(i.href);}else{d.documentElement.classList.add('is-ios');}}})();")

DL = {
 'en': dict(title='Get SACKGRAM', play='Get it on Google Play',
            android='On an Android phone, this page opens Google Play by itself.',
            devices='On an iPhone this page opens the App Store, and on an Android phone Google Play, by itself.',
            ios='The iPhone version is in preparation.', appstore='Download on the App Store',
            qr="Scan with your phone's camera to get it right away."),
 'ko': dict(title='SACKGRAM 받기', play='Google Play에서 받기',
            android='Android 휴대폰에서는 이 페이지가 Google Play를 바로 엽니다.',
            devices='iPhone에서는 App Store, Android 휴대폰에서는 Google Play가 바로 열립니다.',
            ios='iPhone 버전은 준비 중입니다.', appstore='App Store에서 받기',
            qr='휴대폰 카메라로 찍으면 바로 받을 수 있습니다.'),
 'de': dict(title='SACKGRAM herunterladen', play='Jetzt bei Google Play',
            android='Auf einem Android-Telefon öffnet diese Seite Google Play automatisch.',
            devices='Auf einem iPhone öffnet diese Seite automatisch den App Store, auf einem Android-Telefon Google Play.',
            ios='Die iPhone-Version ist in Vorbereitung.', appstore='Laden im App Store',
            qr='Mit der Kamera Ihres Telefons scannen und direkt herunterladen.'),
 'es': dict(title='Descargar SACKGRAM', play='Disponible en Google Play',
            android='En un teléfono Android, esta página abre Google Play automáticamente.',
            devices='En un iPhone, esta página abre la App Store automáticamente, y en un teléfono Android, Google Play.',
            ios='La versión para iPhone está en preparación.', appstore='Descargar en la App Store',
            qr='Escanéelo con la cámara de su teléfono para descargarlo al instante.'),
 'fr': dict(title='Télécharger SACKGRAM', play='Disponible sur Google Play',
            android="Sur un téléphone Android, cette page ouvre Google Play d'elle-même.",
            devices="Sur un iPhone, cette page ouvre l'App Store d'elle-même, et sur un téléphone Android, Google Play.",
            ios="La version iPhone est en préparation.", appstore="Télécharger dans l'App Store",
            qr="Scannez-le avec l'appareil photo de votre téléphone pour le télécharger directement."),
 'id': dict(title='Unduh SACKGRAM', play='Dapatkan di Google Play',
            android='Di ponsel Android, halaman ini membuka Google Play secara otomatis.',
            devices='Di iPhone, halaman ini membuka App Store secara otomatis, dan di ponsel Android, Google Play.',
            ios='Versi iPhone sedang disiapkan.', appstore='Unduh di App Store',
            qr='Pindai dengan kamera ponsel Anda untuk langsung mengunduhnya.'),
 'it': dict(title='Scarica SACKGRAM', play='Disponibile su Google Play',
            android='Su un telefono Android, questa pagina apre Google Play da sola.',
            devices="Su un iPhone questa pagina apre da sola l'App Store, su un telefono Android Google Play.",
            ios="La versione per iPhone è in preparazione.", appstore="Scarica dall'App Store",
            qr='Lo inquadri con la fotocamera del telefono per scaricarlo subito.'),
 'ja': dict(title='SACKGRAM を入手', play='Google Play で手に入れよう',
            android='Android の端末では、このページが自動で Google Play を開きます。',
            devices='iPhone では App Store、Android の端末では Google Play が、このページから自動で開きます。',
            ios='iPhone 版は準備中です。', appstore='App Store からダウンロード',
            qr='スマートフォンのカメラで読み取ると、すぐに入手できます。'),
 'pt': dict(title='Baixar o SACKGRAM', play='Disponível no Google Play',
            android='Em um celular Android, esta página abre o Google Play sozinha.',
            devices='Em um iPhone, esta página abre a App Store sozinha, e em um celular Android, o Google Play.',
            ios='A versão para iPhone está em preparação.', appstore='Baixar na App Store',
            qr='Aponte a câmera do celular para baixar na hora.'),
 'ru': dict(title='Скачать SACKGRAM', play='Доступно в Google Play',
            android='На телефоне Android эта страница сама откроет Google Play.',
            devices='На iPhone эта страница сама откроет App Store, а на телефоне Android — Google Play.',
            ios='Версия для iPhone готовится.', appstore='Загрузите в App Store',
            qr='Наведите камеру телефона, чтобы сразу скачать приложение.'),
 'th': dict(title='ดาวน์โหลด SACKGRAM', play='ดาวน์โหลดที่ Google Play',
            android='บนโทรศัพท์ Android หน้านี้จะเปิด Google Play ให้โดยอัตโนมัติ',
            devices='บน iPhone หน้านี้จะเปิด App Store และบนโทรศัพท์ Android จะเปิด Google Play ให้โดยอัตโนมัติ',
            ios='เวอร์ชัน iPhone อยู่ระหว่างการเตรียมการ', appstore='ดาวน์โหลดได้ที่ App Store',
            qr='สแกนด้วยกล้องโทรศัพท์เพื่อดาวน์โหลดได้ทันที'),
 'vi': dict(title='Tải SACKGRAM', play='Tải trên Google Play',
            android='Trên điện thoại Android, trang này sẽ tự mở Google Play.',
            devices='Trên iPhone, trang này sẽ tự mở App Store, còn trên điện thoại Android là Google Play.',
            ios='Phiên bản iPhone đang được chuẩn bị.', appstore='Tải về trên App Store',
            qr='Quét bằng camera điện thoại để tải ngay.'),
 'zh': dict(title='获取 SACKGRAM', play='在 Google Play 上获取',
            android='在 Android 手机上，本页面会自动打开 Google Play。',
            devices='在 iPhone 上，本页面会自动打开 App Store；在 Android 手机上，会自动打开 Google Play。',
            ios='iPhone 版本正在准备中。', appstore='在 App Store 下载',
            qr='用手机相机扫描即可直接获取。'),
 'ar': dict(title='احصل على SACKGRAM', play='احصل عليه من Google Play',
            android='على هاتف Android، تفتح هذه الصفحة Google Play تلقائيًا.',
            devices='على iPhone تفتح هذه الصفحة App Store تلقائيًا، وعلى هاتف Android تفتح Google Play.',
            ios='إصدار iPhone قيد الإعداد.', appstore='التنزيل من App Store',
            qr='امسح الرمز بكاميرا هاتفك لتحصل على التطبيق مباشرة.'),
}

# Google's own badge artwork, one file per language, committed under
# assets/google-play/ (fetch: tools/fetch_play_badges.ps1, check:
# tools/check_play_badges.py). ⚠ NEVER HOTLINKED from Google: that would hand a
# visitor's IP address to a third party before they have chosen anything, the
# same rule /i/ follows. Used unmodified; the stylesheet only sets its height.
# Google's badge file names use pt-br and zh-cn for the two languages whose
# code here is shorter.
BADGE_CODE = {'pt': 'pt-br', 'zh': 'zh-cn'}

# Required by Google Play's badge guidelines wherever the badge appears. Kept in
# Google's own English wording on every language's page, as a legal notice.
PLAY_TRADEMARK = 'Google Play and the Google Play logo are trademarks of Google LLC.'

QR_SVG = open(os.path.join(ROOT, 'tools/qr/download.svg'), encoding='utf-8').read().strip()


# The App Store badge: Apple's own localized artwork from its Marketing
# Resources toolbox (toolbox.marketingtools.apple.com, black badge, one SVG per
# language; fetch: tools/fetch_appstore_badges.py), saved in assets/app-store/
# and used unmodified — never hotlinked,
# for the same reason as the Play badge. Apple's guidelines, followed here:
# the black badge wherever other store badges appear; the App Store badge
# FIRST when shown with them; at least 40px tall on screen; clear space of a
# quarter of its height on every side (the stylesheet's gap and margin); the
# same visual height as the badge beside it. Google's PNGs carry their own
# transparent padding, so the App Store badge is sized to the Play badge's
# VISIBLE height: 190 of 250 px in most languages, 167 of 250 in en and ar,
# whose PNGs Google pads differently (measured 2026-10-18).
PLAY_BADGE_PADDED = {'en', 'ar'}

STORE_TRADEMARKS = (PLAY_TRADEMARK + ' Apple and the Apple logo are trademarks of Apple Inc., '
                    'registered in the U.S. and other countries. App Store is a service mark of Apple Inc.')


def get_app_block(lang, cur_dir, play_href, ios_note=False, appstore_href=None):
    """The QR + badge block on the home pages and /download. The QR is shown
    on a computer only (the stylesheet hides it on a phone, where the badges
    are the whole block). With APP_STORE_URL set, the App Store badge comes
    first and the Play badge beside it; until then /download (ios_note=True)
    shows the "iPhone version in preparation" line instead."""
    t = DL[lang]
    root = rel(cur_dir, "")
    badge = f'{root}assets/google-play/{lang}.png'
    qr = QR_SVG.replace('<svg ', f'<svg role="img" aria-label="QR — sackgram.com/download" ', 1)
    if APP_STORE_URL:
        size = ' as-sm' if lang in PLAY_BADGE_PADDED else ''
        appstore = (f'<a id="appstore-link" class="get-app-appstore{size}" '
                    f'href="{html.escape(appstore_href or APP_STORE_URL)}">'
                    f'<img src="{root}assets/app-store/{lang}.svg" alt="{html.escape(t["appstore"])}"></a>')
        tm, ios_html = STORE_TRADEMARKS, ''
    else:
        appstore, tm = '', PLAY_TRADEMARK
        ios_html = f'          <p class="get-app-ios">{esc(t["ios"])}</p>\n' if ios_note else ''
    return (f'        <div class="get-app" role="group" aria-label="{html.escape(t["title"])}">\n'
            f'          <div class="get-app-qr">\n            {qr}\n'
            f'            <p>{esc(t["qr"])}</p>\n          </div>\n'
            f'          <div class="get-app-badges">{appstore}'
            f'<a id="play-link" class="get-app-badge" href="{html.escape(play_href)}">'
            f'<img src="{badge}" alt="{html.escape(t["play"])}"></a></div>\n'
            f'          <p class="get-app-tm" lang="en" dir="ltr">{tm}</p>\n'
            + ios_html +
            '        </div>\n')


def download_csp():
    import base64, hashlib
    h = base64.b64encode(hashlib.sha256(DOWNLOAD_SCRIPT.encode('utf-8')).digest()).decode()
    # img-src 'self' since 2026-10-09: the Play badge is a local file.
    return ('    <meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'self\'; '
            f"script-src 'sha256-{h}'; img-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'\">\n"
            '    <meta name="referrer" content="no-referrer">\n')


def play_channel_url(channel):
    """The Play link for a channel page: the referrer is URL-encoded once,
    the form Google's own Play URL builder produces."""
    campaign = DOWNLOAD_CHANNELS[channel]
    ref = f'utm_source%3D{channel}' + (f'%26utm_campaign%3D{campaign}' if campaign else '')
    return f'{PLAY_URL}&referrer={ref}'


def appstore_channel_url(channel):
    """The App Store link for a channel page, in Apple's campaign-link form."""
    if 'PLACEHOLDER' in APP_STORE_PROVIDER_TOKEN and os.environ.get('SG_ALLOW_PT_PLACEHOLDER') != '1':
        sys.exit('APP_STORE_PROVIDER_TOKEN is still the placeholder; set it before building '
                 'the channel pages (or SG_ALLOW_PT_PLACEHOLDER=1 for a draft build).')
    campaign = DOWNLOAD_CHANNELS[channel]
    ct = channel + (f'-{campaign}' if campaign else '')
    assert len(ct) <= 40, ct  # Apple's limit for ct
    return (f'https://apps.apple.com/app/apple-store/id{APP_STORE_ID}'
            f'?pt={APP_STORE_PROVIDER_TOKEN}&ct={ct}&mt=8')


def build_download(lang, channel=None):
    t = DL[lang]
    url = play_channel_url(channel) if channel else PLAY_URL
    appstore = appstore_channel_url(channel) if channel and APP_STORE_URL else None
    page = 'download' + (f'/{channel}' if channel else '')
    # The note under the badges names both phones once APP_STORE_URL is set
    # (the script then sends an iPhone to the App Store too); until then it
    # names Android alone, and the stylesheet hides it on an iPhone.
    note_class, note_key = (('get-app-devices', 'devices') if APP_STORE_URL
                            else ('get-app-android', 'android'))
    main = ('        <!-- Generated by tools/build_pages.py (build_download). Link track PR 6:\n'
            '             no request, no storage; a channel path only tags the two store links\n'
            '             (Play utm_source, App Store ct), which the stores count. The QR code\n'
            '             carries none. -->\n'
            f'        <h1>{esc(t["title"])}</h1>\n'
            + get_app_block(lang, page_path(lang, page), url, ios_note=True, appstore_href=appstore) +
            f'        <p class="{note_class}">{esc(t[note_key])}</p>\n')
    write_page(lang, page, t['title'], t['title'], '', main,
               head_extra=download_csp(), tail_html=f'    <script>{DOWNLOAD_SCRIPT}</script>\n')


# ---------- /i/ — the invite landing page (twelve languages since 2026-10-17, fourteen since 2026-11-17) ----------

# Every link the app issues is https://sackgram.com/i/#c/TOKEN or #g/TOKEN, so
# /i/ (English) is where everybody lands; /<lang>/i/ are the translations,
# reached from the language list (or the one-line suggestion below), never by
# a redirect. ⚠ THE TRANSLATIONS ARE NOT UNDER /i/ ON PURPOSE: the Android App
# Link (pathPrefix "/i/") and the iOS Universal Link (AASA "/i/*") both match
# /i/ only, so /ko/i/ is always a web page and never handed to the app with a
# path the app does not parse.
#
# Text: tools/invite/<lang>.json. Feature words follow each language's app
# strings (ARB): invite link, sign up.
#
# The store links. Android sees Google Play, an iPhone/iPad sees the App Store
# line, a computer or anything unrecognised (and every browser without
# JavaScript) sees both. Nothing redirects: the reader has to be able to read
# the instructions first. The App Store line is the "in preparation" sentence
# until APP_STORE_URL (above, in the /download section) is set — that one line
# changes /download and every /i/ page together.

def invite_text(lang):
    return json.load(open(os.path.join(ROOT, 'tools/invite', f'{lang}.json'), encoding='utf-8'))


def invite_script():
    """One script, byte-identical on all fourteen pages, so one CSP hash covers
    them. The language suggestions are written into it from tools/invite."""
    sugg = ','.join(f"{l}:{json.dumps(invite_text(l)['suggest'], ensure_ascii=False)}"
                    for l in LANGS if l != 'en')
    return r"""(function () {
  var d = document, h = d.documentElement, ua = navigator.userAgent;
  // 1. Which store line to show. A class on <html>; the stylesheet hides the
  // other store. iPadOS reports itself as a Mac, hence the touch-point test.
  // Anything else (a computer, an unknown browser) keeps both.
  var android = /Android/i.test(ua);
  var ios = !android && (/iPhone|iPad|iPod/i.test(ua) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1));
  if (android) h.classList.add('inv-android');
  else if (ios) h.classList.add('inv-ios');

  // Only the two shapes the app issues: #c/TOKEN (personal) and #g/TOKEN
  // (group invite or signboard). A token is letters, digits, '.', '_' and '-'
  // (a Firestore document id, which a group link may follow with a '.' and a
  // base64url secret). Anything else, including a value that could break out
  // of the intent: syntax with a ';' or '#', is carried nowhere.
  var m = /^#([cg])(?:\/|%2F)([A-Za-z0-9._-]{1,128})$/i.exec(location.hash);
  var fragment = m ? m[1].toLowerCase() + '/' + m[2] : '';

  // 2. On the English page only: offer the browser's own language as one link.
  // An offer, not a redirect -- the reader chooses (site rule, 2026-10-06).
  if (h.lang === 'en') {
    var S = {""" + sugg + r"""};
    var prefs = navigator.languages || [navigator.language || ''];
    for (var i = 0; i < prefs.length; i++) {
      var t = String(prefs[i]).toLowerCase(), c = t.split('-')[0];
      // The Chinese page is Simplified; a Traditional reader is not offered it.
      if (c === 'zh' && /-(tw|hk|mo|hant)\b/.test(t)) continue;
      if (c === 'en') break;
      var to = S[c] && d.querySelector('.lang-list a[lang="' + c + '"]');
      if (to) {
        var a = d.getElementById('lang-suggest-link');
        a.textContent = S[c];
        a.setAttribute('href', to.getAttribute('href'));
        a.setAttribute('lang', c);
        if (c === 'ar') a.setAttribute('dir', 'rtl');
        d.getElementById('lang-suggest').hidden = false;
        break;
      }
    }
  }

  if (!m) return;

  // 3. Switching language keeps the invite: every language link (and the
  // suggestion) carries the checked fragment. A fragment is never sent to a
  // server, so this moves nothing off the phone.
  var links = d.querySelectorAll('.lang-list a, #lang-suggest-link');
  for (var j = 0; j < links.length; j++) {
    var href = links[j].getAttribute('href');
    if (href) links[j].setAttribute('href', href.split('#')[0] + '#' + fragment);
  }

  // The address the app issues (and App Links / Universal Links match), rebuilt
  // from the checked value rather than copied from location.href, so nothing
  // else travels on.
  var here = 'https://sackgram.com/i/#' + fragment;
  var box = d.getElementById('open-app'), button = d.getElementById('open-app-link');
  var kakao = /KAKAOTALK/i.test(ua);
  // Ask KakaoTalk to hand the link to the system, where the verified App Link
  // or Universal Link opens Sackgram (or, without the app, the phone's browser
  // shows /i/). The whole address is in the url= value, so the token stays in
  // the "#" part of it. kakaotalk:// is KakaoTalk's own, not ours: this page
  // adds NO custom scheme for Sackgram, which any app could claim on an iPhone.
  var kakaoOut = 'kakaotalk://web/openExternal?url=' + encodeURIComponent(here);

  // ONCE per tab: the flag is set BEFORE leaving, and if it cannot be stored
  // nothing is attempted, so a reload, Back or a language switch can never
  // bounce the page in a loop. The button stays either way.
  function once(key) {
    try {
      if (sessionStorage.getItem(key)) return false;
      sessionStorage.setItem(key, '1');
      return true;
    } catch (e) {
      return false;
    }
  }

  if (android) {
    // This page in its own language, for the browser to come back to.
    var page = h.getAttribute('data-invite-page');
    if (!/^(?:[a-z]{2}\/)?i\/$/.test(page || '')) page = 'i/';
    var back = 'https://sackgram.com/' + page + '#' + fragment;

    // 4. The button, for every Android browser. Android rebuilds the link as
    // https://sackgram.com/i/#FRAGMENT (Intent.parseUri splits at the LAST '#',
    // the one before "Intent;"), and package= means only the Sackgram app can
    // receive it. Without the app, Chrome goes to the fallback: this same page,
    // in the language the reader is reading.
    button.href =
      'intent://sackgram.com/i/#' + fragment +
      '#Intent;scheme=https;package=com.sackgram.labs;S.browser_fallback_url=' +
      encodeURIComponent(back) + ';end';
    box.hidden = false;

    // 5. KakaoTalk's in-app browser.
    if (kakao && once('sackgram-kakao-handoff')) location.href = kakaoOut;
    return;
  }

  // 6. iPhone and iPad (added 2026-11-03). Outside a messenger there is nothing
  // to do here, and no button: a link to this same page would go nowhere, and
  // a Universal Link does not fire for a tap on its own domain.
  if (!ios) return;

  // KakaoTalk: device test 2026-11-03 -- opening kakaoOut from a KakaoTalk chat
  // on an iPhone opened the app and went straight into the group. The button
  // is the same address, for when KakaoTalk refuses a move no person pressed.
  if (kakao) {
    button.href = kakaoOut;
    box.hidden = false;
    if (once('sackgram-kakao-handoff')) location.href = kakaoOut;
    return;
  }

  // LINE: its documented openExternalBrowser=1 parameter. ⚠ THE TOKEN STAYS
  // AFTER THE "#": only the parameter is a query, so the request to this site
  // carries no token. The app reads the path and the fragment and ignores it.
  if (/\bLine\/\d/.test(ua)) {
    var lineOut = 'https://sackgram.com/i/?openExternalBrowser=1#' + fragment;
    button.href = lineOut;
    box.hidden = false;
    if (once('sackgram-line-handoff')) location.href = lineOut;
    return;
  }

  // Instagram, Facebook and Zalo offer no documented way out, so the reader is
  // told where their own menu is. x-safari-https:// is deliberately not used:
  // reports conflict on whether it still works, and it is undocumented.
  // Zalo added 2026-11-18 (Eric): its in-app browser identifies itself as
  // "Zalo iOS/<n>" and/or "ZaloTheme/<x>" (older builds "Zalo/<version>");
  // no Zalo document describes an escape. Not device-tested — see README,
  // "Zalo: what to test on a device".
  if (/\bInstagram\b|FBAN|FBAV|FB_IAB|\bZalo/.test(ua)) d.getElementById('inapp-hint').hidden = false;
})();"""


def invite_csp(script):
    import base64, hashlib
    h = base64.b64encode(hashlib.sha256(script.encode('utf-8')).digest()).decode()
    return (
        "    <!-- Not content anyone should find by searching: this page is the far end\n"
        "         of a code somebody was handed, not a page of the site. -->\n"
        '    <meta name="robots" content="noindex">\n'
        "    <!-- ⚠ THIS PAGE MAKES NO REQUEST BUT ITS OWN STYLESHEET, AND THE\n"
        "         CONTENT-SECURITY-POLICY BELOW ENFORCES IT RATHER THAN ONLY PROMISING\n"
        "         IT. `connect-src 'none'` refuses fetch, XHR, beacons and WebSockets;\n"
        "         `img-src 'none'` refuses a tracking pixel (and is why the store\n"
        "         links are text, not badge images); the one script is allowed by its\n"
        "         SHA-256 and nothing else runs. The hash is computed by\n"
        "         tools/build_pages.py from invite_script(), so edit the script there and\n"
        "         rebuild — an edit made here only is refused by the browser (it fails\n"
        "         CLOSED: the button simply never appears).\n"
        "         No analytics, no web fonts, no remote images: the person reading this\n"
        "         is a stranger meeting SACKGRAM for the first time and has not agreed\n"
        "         to anything yet. -->\n"
        '    <meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'self\'; '
        f"script-src 'sha256-{h}'; img-src 'none'; connect-src 'none'; form-action 'none'; base-uri 'none'\">\n"
        '    <meta name="referrer" content="no-referrer">\n')


def build_invite(lang, script):
    t = invite_text(lang)
    dl = DL[lang]
    page = 'i'
    d = page_path(lang, page)
    home = rel(d, page_path(lang, ''))
    if APP_STORE_URL:
        ios_store = (f'<p class="store-ios"><a id="appstore-link" class="open-app" '
                     f'href="{html.escape(APP_STORE_URL)}">{esc(dl["appstore"])}</a></p>')
    else:
        ios_store = f'<p class="store-ios">{t["ios_prep"]}</p>'
    suggest = ('        <!-- Filled and shown by the script on the English page only, when the\n'
               "             browser's first preferred language is one of the other thirteen. -->\n"
               '        <p id="lang-suggest" class="lang-suggest" hidden><a id="lang-suggest-link" href="./"></a></p>\n'
               if lang == 'en' else '')
    main = (
        f'        <!-- Generated by tools/build_pages.py (build_invite) from tools/invite/{lang}.json. -->\n'
        + suggest +
        f'        <h1>{t["title"]}</h1>\n'
        f'        <p class="lede">{t["lede"]}</p>\n\n'
        '        <div class="card">\n'
        '          <!-- A link tapped in KakaoTalk opens here, in KakaoTalk\'s own browser,\n'
        '               on a phone that HAS the app (device test 2026-09-30): a messenger\'s\n'
        '               in-app browser loads the page itself, so App Links never run. -->\n'
        f'          <p>{t["installed"]}</p>\n'
        '          <!-- ⚠ HIDDEN UNTIL THE SCRIPT SHOWS IT: on Android, or inside KakaoTalk or\n'
        '               LINE on an iPhone, and only when the link carries an invite this page\n'
        '               recognises. -->\n'
        '          <div id="open-app" hidden>\n'
        f'            <p>{t["open_hint"].format(btn=t["btn"])}</p>\n'
        f'            <p><a id="open-app-link" class="open-app" href="./">{t["btn"]}</a></p>\n'
        '          </div>\n'
        '          <!-- Shown by the script inside Instagram, Facebook or Zalo on an iPhone. -->\n'
        f'          <p id="inapp-hint" hidden>{t["inapp_hint"]}</p>\n'
        '          <!-- A plain fact a person can check against a link they were sent. It\n'
        '               must stay true for every link the app issues (personal and group\n'
        '               invites and signboards are all https://sackgram.com/i/ then "#"). -->\n'
        f'          <p>{t["address"]}</p>\n'
        '        </div>\n\n'
        f'        <h2>{t["what_h"]}</h2>\n'
        f'        <p>{t["what"]}</p>\n'
        f'        <p>{t["more"].format(home=home)}</p>\n\n'
        f'        <h2>{t["get_h"]}</h2>\n'
        '        <!-- Android: .store-android only; iPhone/iPad: .store-ios only; anything\n'
        '             else, or no JavaScript: both (the script sets inv-android / inv-ios\n'
        '             on <html>, style.css hides the other store).\n'
        '             ⚠ THE STORE URLS CARRY NOTHING FROM THE INCOMING LINK — no referrer,\n'
        '             no campaign tag, no token — which keeps the next section true.\n'
        '             The App Store line is a sentence until APP_STORE_URL is set in\n'
        '             tools/build_pages.py. "Messages, Mail or Notes" because a link\n'
        '             tapped on THIS page, inside Safari, stays in Safari — iOS opens a\n'
        '             Universal Link from another app, not from the same site. -->\n'
        f'        <p class="store-android"><a class="open-app" href="{html.escape(PLAY_URL)}">{esc(dl["play"])}</a></p>\n'
        f'        {ios_store}\n'
        f'        <p class="store-ios">{t["ios_links"]}</p>\n\n'
        f'        <h2>{t["after_h"]}</h2>\n'
        '        <!-- ⚠ Installing does NOT open the invitation: nothing carries the link\n'
        '             through the store (deferred install hand-off postponed). The second\n'
        '             sentence is only about a link opened in the app BEFORE sign-up,\n'
        '             which the app keeps until sign-up is finished. -->\n'
        f'        <p>{t["after1"]}</p>\n'
        f'        <p>{t["after2"]}</p>\n\n'
        '        <div class="card">\n'
        '          <!-- ⚠ THIS SENTENCE BINDS THE FORMAT OF EVERY LINK THAT POINTS HERE.\n'
        '               It is true because the part of the link that identifies a code is\n'
        '               the URL FRAGMENT (after "#"), which browsers never send to a\n'
        '               server — absent from server logs, from the Referer header and from\n'
        '               our hosting provider, by construction. It stops being true the\n'
        '               moment a link puts that value in the PATH; delete it in that same\n'
        '               change. The script reads the fragment and puts it only into the\n'
        '               language links (same site, fragment still never sent), the\n'
        '               intent: address (package= pins it to the SACKGRAM app) and, inside\n'
        '               KakaoTalk only, kakaotalk://web/openExternal — KakaoTalk already\n'
        '               holds the whole link. Keep that true or change the sentence. -->\n'
        f'          <p>{t["privacy"]}</p>\n'
        '        </div>\n')
    write_page(lang, page, t['title'], html.unescape(t['desc']), None, main,
               head_extra=invite_csp(script), tail_html=f'    <script>{script}</script>\n',
               html_attrs=f' data-invite-page="{d}"')


# ---------- /m/ — a message shared from the app as a link (ADDED 2026-12-19) ----------
#
# ⚠ THE ONE PAGE ON THIS SITE THAT MAKES A REQUEST, and the README says so.
# The link is https://sackgram.com/m/#{id}.{key}: both parts after the "#", so
# neither reaches GitHub Pages. The script sends the id — and only the id — to
# M_FUNCTION_URL (and M_WATCH_URL), gets back two encrypted strings, and opens them in the
# browser with the key, which never leaves the page. Every other page keeps
# connect-src 'none'. With M_FUNCTION_URL empty the page cannot connect
# anywhere and says it could not reach SACKGRAM.
M_FUNCTION_URL = 'https://us-central1-sackgram-a5044.cloudfunctions.net/openSharedLink'
# While the text is on the screen the page waits on this one, which answers
# when the message is gone (ADDED 2026-12-31). It is sent the id, as above.
M_WATCH_URL = 'https://us-central1-sackgram-a5044.cloudfunctions.net/watchSharedLink'


def m_strings():
    return json.load(open(os.path.join(ROOT, 'tools/m/strings.json'), encoding='utf-8'))


def m_script():
    texts = json.dumps(m_strings(), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    return (
        '\n(function () {\n'
        '  "use strict";\n'
        f'  var URL_ = {json.dumps(M_FUNCTION_URL)};\n'
        f'  var WATCH_ = {json.dumps(M_WATCH_URL)};\n'
        f'  var T = {texts};\n'
        '  var langs = (navigator.languages || [navigator.language || "en"]).map(function (l) { return String(l).slice(0, 2).toLowerCase(); });\n'
        '  var lang = "en";\n'
        '  for (var i = 0; i < langs.length; i++) { if (T[langs[i]]) { lang = langs[i]; break; } }\n'
        '  var t = T[lang];\n'
        '  document.documentElement.lang = lang;\n'
        '  if (lang === "ar") document.documentElement.dir = "rtl";\n'
        '  document.title = t.title;\n'
        '  function show(id, text) {\n'
        '    ["m-opening", "m-message", "m-gone", "m-again", "m-error"].forEach(function (k) { document.getElementById(k).hidden = k !== id; });\n'
        '    if (text !== undefined) document.getElementById(id === "m-message" ? "m-text" : id).textContent = text;\n'
        '  }\n'
        '  document.getElementById("m-about").textContent = t.about;\n'
        '  document.getElementById("m-home").textContent = t.home;\n'
        '  document.getElementById("m-gone-h").textContent = t.gone_h;\n'
        '  document.getElementById("m-gone-p").textContent = t.gone;\n'
        '  show("m-opening", t.opening);\n'
        '  function bytes(b64) {\n'
        '    var s = atob(b64.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((b64.length + 3) % 4));\n'
        '    var out = new Uint8Array(s.length);\n'
        '    for (var i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);\n'
        '    return out;\n'
        '  }\n'
        '  // base64(nonce 12 | ciphertext | tag 16), AES-256-GCM, opened to UTF-8.\n'
        '  function openWith(rawKey, packed) {\n'
        '    var b = bytes(packed);\n'
        '    return crypto.subtle.importKey("raw", rawKey, "AES-GCM", false, ["decrypt"]).then(function (k) {\n'
        '      return crypto.subtle.decrypt({ name: "AES-GCM", iv: b.slice(0, 12) }, k, b.slice(12));\n'
        '    }).then(function (plain) { return new TextDecoder().decode(plain); });\n'
        '  }\n'
        '  // ⚠ THE BODY IS THE ID AND NOTHING ELSE. The key stays in this page.\n'
        '  function ask(url, lid, signal) {\n'
        '    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },\n'
        '                        body: JSON.stringify({ lid: lid }), cache: "no-store", credentials: "omit",\n'
        '                        referrerPolicy: "no-referrer", redirect: "error", signal: signal });\n'
        '  }\n'
        '  // Only the newest open() may touch the page: `run` changes on each one, and\n'
        '  // when the text is taken away.\n'
        '  var run = 0, stop = null;\n'
        '  function clear() {\n'
        '    run++;\n'
        '    if (stop) { stop.abort(); stop = null; }\n'
        '    document.getElementById("m-text").textContent = "";\n'
        '  }\n'
        '  function end(id, text) { clear(); show(id, text); }\n'
        '  function open() {\n'
        '    clear();\n'
        '    var mine = run;\n'
        '    var m = /^#([0-9a-f]{32})\\.([A-Za-z0-9_-]{43})$/.exec(location.hash);\n'
        '    if (!m || !window.crypto || !crypto.subtle) { show("m-error", t.broken); return; }\n'
        '    var lid = m[1], key = bytes(m[2]);\n'
        '    if (!URL_) { show("m-error", t.offline); return; }\n'
        '    show("m-opening", t.opening);\n'
        '    ask(URL_, lid).then(function (r) {\n'
        '      if (mine !== run) return null;\n'
        '      if (r.status === 404) { end("m-gone"); return null; }\n'
        '      if (!r.ok) throw new Error("status");\n'
        '      return r.json().then(function (p) {\n'
        '        if (mine !== run) return null;\n'
        '        if (p.v !== 1 || p.kind !== "text") { end("m-error", t.broken); return null; }\n'
        '        return openWith(key, p.wrappedKey).then(function (k64) { return openWith(bytes(k64), p.ct); })\n'
        '          .then(function (text) {\n'
        '            if (mine !== run) return;\n'
        '            show("m-message", text);\n'
        '            watch(lid, mine, Date.now(), Date.now());\n'
        '          }, function () { if (mine === run) end("m-error", t.broken); });\n'
        '      });\n'
        '    }).catch(function () { if (mine === run) end("m-error", t.offline); });\n'
        '  }\n'
        '  // The text stays only while the server says it is still there. One request\n'
        '  // waits up to a minute and is answered the moment the message is gone. If\n'
        '  // that one fails, a quick question decides; with no answer to it for GRACE\n'
        '  // the text is taken away. After LONGEST the page stops waiting, and a tap\n'
        '  // opens the link again from the start.\n'
        '  var HOLD = 60000, QUICK = 10000, RETRY = 4000, GRACE = 70000, LONGEST = 600000;\n'
        '  function still(url, limit, lid, mine, yes, no) {\n'
        '    var ctl = new AbortController();\n'
        '    stop = ctl;\n'
        '    var timer = setTimeout(function () { ctl.abort(); }, limit);\n'
        '    ask(url, lid, ctl.signal).then(function (r) {\n'
        '      clearTimeout(timer);\n'
        '      if (mine !== run) return;\n'
        '      if (r.status === 404) end("m-gone"); else if (r.ok) yes(); else no();\n'
        '    }, function () { clearTimeout(timer); if (mine === run) no(); });\n'
        '  }\n'
        '  function watch(lid, mine, since, sure) {\n'
        '    if (Date.now() - since > LONGEST) { end("m-again", t.again); return; }\n'
        '    still(WATCH_, HOLD, lid, mine, function () { watch(lid, mine, since, Date.now()); },\n'
        '          function () { later(lid, mine, since, sure); });\n'
        '  }\n'
        '  function later(lid, mine, since, sure) {\n'
        '    if (Date.now() - sure > GRACE) { end("m-again", t.again); return; }\n'
        '    setTimeout(function () {\n'
        '      if (mine !== run) return;\n'
        '      still(URL_, QUICK, lid, mine, function () { watch(lid, mine, since, Date.now()); },\n'
        '            function () { later(lid, mine, since, sure); });\n'
        '    }, RETRY + Math.random() * RETRY);\n'
        '  }\n'
        '  open();\n'
        '  document.getElementById("m-again").addEventListener("click", open);\n'
        '  // Out of sight, the text is not kept; back in sight, the link is asked again.\n'
        '  document.addEventListener("visibilitychange", function () {\n'
        '    if (document.visibilityState === "hidden") clear(); else open();\n'
        '  });\n'
        '  window.addEventListener("pageshow", function (e) { if (e.persisted) open(); });\n'
        '  window.addEventListener("pagehide", clear);\n'
        '  window.addEventListener("hashchange", open);\n'
        '})();\n')


def m_csp(script):
    import base64, hashlib
    h = base64.b64encode(hashlib.sha256(script.encode('utf-8')).digest()).decode()
    connect = f'{M_FUNCTION_URL} {M_WATCH_URL}' if M_FUNCTION_URL else "'none'"
    return (
        '    <meta name="robots" content="noindex">\n'
        "    <!-- ⚠ connect-src names TWO addresses, the functions that answer this page\n"
        "         (README: \"One page makes a request\"). Nothing else can be fetched;\n"
        "         the script runs by its SHA-256 only, computed by tools/build_pages.py\n"
        "         from m_script().. -->\n"
        '    <meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'self\'; '
        f"script-src 'sha256-{h}'; img-src 'none'; connect-src {connect}; form-action 'none'; base-uri 'none'\">\n"
        '    <meta name="referrer" content="no-referrer">\n'
        '    <meta http-equiv="Cache-Control" content="no-store">\n')


def build_m():
    """/m/ only — one page for every language (the link carries no language;
    the script picks the reader's from the fourteen, English otherwise)."""
    script = m_script()
    en = m_strings()['en']
    s = ('<!DOCTYPE html>\n<html lang="en">\n  <head>\n    <meta charset="utf-8">\n'
         + m_csp(script) +
         '    <meta name="viewport" content="width=device-width, initial-scale=1">\n'
         f'    <title>{esc(en["title"])}</title>\n'
         # The preview another app makes of the link: this word and nothing else.
         f'    <meta property="og:title" content="{esc(en["title"])}">\n'
         '    <meta name="theme-color" content="#FFA6CA">\n'
         '    <link rel="stylesheet" href="../style.css">\n'
         '  </head>\n  <body class="m-page">\n'
         '    <!-- Generated by tools/build_pages.py (build_m) from tools/m/strings.json. -->\n'
         '    <header class="site-header">\n      <div class="wrap">\n'
         '        <a class="brand" href="../">SACK<span>GRAM</span></a>\n'
         '      </div>\n    </header>\n'
         '    <main>\n      <div class="wrap">\n'
         f'        <p id="m-opening" class="lede">{esc(en["opening"])}</p>\n'
         '        <div id="m-message" class="card" hidden><p id="m-text" class="m-text"></p></div>\n'
         '        <div id="m-gone" class="card" hidden><h1 id="m-gone-h"></h1><p id="m-gone-p"></p></div>\n'
         '        <button id="m-again" class="m-again" type="button" hidden></button>\n'
         '        <p id="m-error" class="lede" hidden></p>\n'
         '        <noscript><p>This page needs JavaScript to open the message.</p></noscript>\n'
         '        <p class="m-about"><span id="m-about"></span> <a id="m-home" href="../"></a></p>\n'
         '      </div>\n    </main>\n'
         f'    <script>{script}</script>\n'
         '  </body>\n</html>\n')
    os.makedirs(os.path.join(ROOT, 'm'), exist_ok=True)
    with open(os.path.join(ROOT, 'm', 'index.html'), 'w', encoding='utf-8') as f:
        f.write(s)


def main():
    script = invite_script()
    if sys.argv[1:] == ['--m']:
        build_m()
        return
    if sys.argv[1:] == ['--stores']:
        # Only the pages that carry store links (/i/, /download and, since
        # 2026-10-18, the home pages' badges), which need no app repository
        # checkout — what to run after APP_STORE_URL or a badge change.
        for lang in LANGS:
            build_invite(lang, script)
            build_home(lang)
            build_download(lang)
            for channel in DOWNLOAD_CHANNELS:
                build_download(lang, channel)
        return
    app = sys.argv[1]
    for lang in LANGS:
        build_invite(lang, script)
        build_home(lang)
        build_legal(app, lang, 'privacy')
        build_legal(app, lang, 'terms')
        if lang != 'en':
            build_delete_translated(app, lang)
        build_download(lang)
        for channel in DOWNLOAD_CHANNELS:
            build_download(lang, channel)
    build_m()
    rewrap_english_delete()
    for p in ('support/index.html', 'company/index.html', '404.html'):
        add_list_to_english_only(p)


if __name__ == '__main__':
    main()
