import datetime, os, sqlite3, urllib.parse
import flet as ft
from fpdf import FPDF

APP_DIR = os.getenv("FLET_APP_STORAGE_DATA") or "."
DB = os.path.join(APP_DIR, "atelier.db")


def db_q(sql, params=(), fetch=False):
  with sqlite3.connect(DB) as conn:
    cur = conn.execute(sql, params)
    return cur.fetchall() if fetch else None


def init_db():
  db_q(
      "CREATE TABLE IF NOT EXISTS cmd (id INTEGER PRIMARY KEY AUTOINCREMENT,"
      " cli TEXT, tel TEXT, mod TEXT, mes TEXT, prix REAL, av REAL, dliv TEXT,"
      " stat TEXT, nouv INTEGER DEFAULT 1)"
  )
  try:
    db_q("ALTER TABLE cmd ADD COLUMN nouv INTEGER DEFAULT 1")
  except Exception:
    pass
  db_q(
      "CREATE TABLE IF NOT EXISTS dep (id INTEGER PRIMARY KEY AUTOINCREMENT,"
      " mot TEXT, mnt REAL, dt TEXT)"
  )
  db_q(
      "CREATE TABLE IF NOT EXISTS rec (id INTEGER PRIMARY KEY AUTOINCREMENT,"
      " mot TEXT, mnt REAL, dt TEXT)"
  )
  db_q(
      "CREATE TABLE IF NOT EXISTS cat (id INTEGER PRIMARY KEY AUTOINCREMENT,"
      " ti TEXT, pr REAL, de TEXT, im TEXT)"
  )


def prio(d_str):
  try:
    d = (
        datetime.datetime.strptime(str(d_str), "%Y-%m-%d").date()
        - datetime.date.today()
    ).days
    if d < 0:
      return f"RETARD ({abs(d)}j)", "#FFEBEE", "#C62828", d
    if d == 0:
      return "AUJOURD'HUI", "#FFEBEE", "#C62828", d
    if d <= 2:
      return f"URGENT ({d}j)", "#FFF3E0", "#EF6C00", d
    return f"Dans {d}j", "#E8F5E9", "#2E7D32", d
  except Exception:
    return "Date ?", "#F5F5F5", "#424242", 999


def main(page: ft.Page):
  init_db()
  edit_id = None
  page.title, page.theme_mode, page.padding, page.scroll = (
      "Nizoryah Couture",
      ft.ThemeMode.LIGHT,
      15,
      ft.ScrollMode.AUTO,
  )
  try:
    page.set_allowed_device_orientations([ft.DeviceOrientation.PORTRAIT_UP])
  except Exception:
    pass

  def wa(tel, cli, mod, reste):
    num = "".join(filter(str.isdigit, tel or ""))
    if num:
      msg = (
          f"Bonjour {cli}, votre tenue ({mod}) est prête à l'atelier ! Reste :"
          f" {reste:.0f}."
      )
      page.launch_url(f"https://wa.me{num}?text={urllib.parse.quote(msg)}")

  l_cmd, l_dep, l_rec, l_cat = (
      ft.Column(spacing=10),
      ft.Column(spacing=8),
      ft.Column(spacing=8),
      ft.Column(spacing=10),
  )
  l_cmd, l_dep, l_cat = (
      ft.Column(spacing=10),
      ft.Column(spacing=8),
      ft.Column(spacing=10),
  )
  t_rev, t_dep, t_ben, t_cli = (
      ft.Text("0", size=18, weight="bold", color="#2E7D32"),
      ft.Text("0", size=18, weight="bold", color="#C62828"),
      ft.Text("0", size=20, weight="bold", color="#00796B"),
      ft.Text("0", size=18, weight="bold", color="#1565C0"),
  )

  def edit_cmd(cid, cli, tel, mod, mes, prix, av, dliv):
    nonlocal edit_id
    edit_id = cid
    f_cli.value, f_tel.value, f_mod.value, f_mes.value = cli, tel, mod, mes
    f_prix.value, f_av.value, f_date.value = str(prix), str(av), dliv
    nav("new")

  def refresh():
    rows = sorted(
        db_q(
            "SELECT id,cli,tel,mod,mes,prix,av,dliv FROM cmd WHERE stat!='Livré'",
            fetch=True,
        ),
        key=lambda r: prio(r[7])[3],
    )
    l_cmd.controls = [ft.Text("Aucune commande.")] if not rows else []
    for cid, cli, tel, mod, mes, prix, av, dliv in rows:
      reste, (lbl, bg, tc, _) = prix - av, prio(dliv)
      b_ed = ft.Button(
          content="Modifier",
          bgcolor="#EF6C00",
          color="white",
          on_click=lambda e, i=cid, cl=cli, t=tel, m=mod, ms=mes, p=prix, a=av, d=dliv: edit_cmd(
              i, cl, t, m, ms, p, a, d
          ),
      )
      b_wa = ft.Button(
          content="WhatsApp",
          bgcolor="#25D366",
          color="white",
          on_click=lambda e, t=tel, cl=cli, m=mod, r=reste: wa(t, cl, m, r),
      )
      b_lv = ft.Button(
          content="Livrer",
          bgcolor="#00796B",
          color="white",
          on_click=lambda e, i=cid, p=prix, r=reste, cl=cli, m=mod: (
              db_q(
                  "INSERT INTO rec (mot,mnt,dt) VALUES (?,?,?)",
                  (f"Solde {cl} ({m})", r, str(datetime.date.today())),
              )
              if r > 0
              else None,
              db_q("UPDATE cmd SET stat='Livré', av=? WHERE id=?", (p, i)),
              refresh(),
          ),
      )
      l_cmd.controls.append(
          ft.Container(
              bgcolor=bg,
              padding=10,
              border_radius=8,
              content=ft.Column([
                  ft.Row(
                      [
                          ft.Text(f"{cli} ({tel})", weight="bold", size=15),
                          ft.Container(
                              bgcolor=tc,
                              padding=5,
                              border_radius=5,
                              content=ft.Text(lbl, color="white", size=11),
                          ),
                      ],
                      alignment="spaceBetween",
                  ),
                  ft.Text(f"Modèle: {mod} | Livraison: {dliv}", size=13),
                  ft.Text(f"Mesures: {mes}", size=12, color="#555555"),
                  ft.Text(
                      f"Total: {prix:.0f} | Reste: {reste:.0f}",
                      weight="bold",
                      size=12,
                  ),
                  ft.Row([b_ed, b_wa, b_lv], spacing=5),
              ]),
          )
      )

    rev = db_q("SELECT COALESCE(SUM(mnt),0) FROM rec", fetch=True)[0][0]
    dep = db_q("SELECT COALESCE(SUM(mnt),0) FROM dep", fetch=True)[0][0]
    nb_cli = db_q("SELECT COUNT(DISTINCT cli) FROM cmd WHERE nouv=1", fetch=True)[0][0]
    t_rev.value, t_dep.value, t_ben.value, t_cli.value = (
        f"{rev:.0f}",
        f"{dep:.0f}",
        f"{rev-dep:.0f}",
        str(nb_cli),
    )

    l_rec.controls = [
        ft.Container(
            bgcolor="#E8F5E9",
            padding=8,
            border_radius=6,
            content=ft.Row(
                [
                    ft.Text(f"{m} ({dt})"),
                    ft.Text(f"+{mt:.0f}", color="#2E7D32", weight="bold"),
                ],
                alignment="spaceBetween",
            ),
        )
        for m, mt, dt in db_q(
            "SELECT mot,mnt,dt FROM rec ORDER BY id DESC LIMIT 10", fetch=True
        )
    ]

    l_dep.controls = [
        ft.Container(
            bgcolor="#F5F5F5",
            padding=8,
            border_radius=6,
            content=ft.Row(
                [
                    ft.Text(f"{m} ({dt})"),
                    ft.Text(f"-{mt:.0f}", color="#C62828", weight="bold"),
                ],
                alignment="spaceBetween",
            ),
        )
        for m, mt, dt in db_q(
            "SELECT mot,mnt,dt FROM dep ORDER BY id DESC LIMIT 10", fetch=True
        )
    ]

    cats = db_q("SELECT id,ti,pr,de,im FROM cat ORDER BY id DESC", fetch=True)
    l_cat.controls = [ft.Text("Catalogue vide.")] if not cats else []
    for cat_id, ti, pr, de, im in cats:
      b_del_cat = ft.Button(
          content="Supprimer",
          bgcolor="#C62828",
          color="white",
          on_click=lambda e, i=cat_id: (
              db_q("DELETE FROM cat WHERE id=?", (i,)),
              refresh(),
          ),
      )
      el = ([ft.Image(src=im, height=180, width=320, border_radius=8)] if im else []) + [
          ft.Row(
              [
                  ft.Text(ti, size=16, weight="bold"),
                  ft.Text(f"{pr:.0f}", size=15, weight="bold", color="#00796B"),
              ],
              alignment="spaceBetween",
          )
      ]
      if de:
        el.append(ft.Text(de, size=12, color="#555555"))
      el.append(b_del_cat)
      l_cat.controls.append(
          ft.Container(
              bgcolor="#E0F2F1",
              padding=10,
              border_radius=10,
              content=ft.Column(el),
          )
      )
    page.update()

  f_cli, f_tel, f_mod, f_mes = (
      ft.TextField(label="Nom client"),
      ft.TextField(label="WhatsApp (ex: 26134...)"),
      ft.TextField(label="Modèle"),
      ft.TextField(label="Mesures"),
  )
  f_prix, f_av, f_date = (
      ft.TextField(label="Prix Total", keyboard_type=ft.KeyboardType.NUMBER),
      ft.TextField(label="Avance", keyboard_type=ft.KeyboardType.NUMBER),
      ft.TextField(
          label="Livraison (AAAA-MM-JJ)",
          value=str(datetime.date.today() + datetime.timedelta(days=3)),
      ),
  )
  f_mot, f_mnt = ft.TextField(label="Motif dépense"), ft.TextField(
      label="Montant", keyboard_type=ft.KeyboardType.NUMBER
  )
  c_ti, c_pr, c_de, c_im = (
      ft.TextField(label="Nom modèle"),
      ft.TextField(label="Prix", keyboard_type=ft.KeyboardType.NUMBER),
      ft.TextField(label="Description"),
      ft.TextField(label="Chemin/lien photo (optionnel)"),
  )

  def new_cmd_form(e):
    nonlocal edit_id
    edit_id = None
    for f in (f_cli, f_tel, f_mod, f_mes, f_prix, f_av):
      f.value = ""
    f_date.value = str(datetime.date.today() + datetime.timedelta(days=3))
    nav("new")

  def save_cmd(e):
    nonlocal edit_id
    if f_cli.value and f_prix.value:
      vals = (
          f_cli.value,
          f_tel.value,
          f_mod.value,
          f_mes.value,
          float(f_prix.value),
          float(f_av.value or 0),
          f_date.value,
      )
      if edit_id:
        old_av = db_q("SELECT av FROM cmd WHERE id=?", (edit_id,), fetch=True)[0][0]
        diff = float(f_av.value or 0) - old_av
        if diff > 0:
          db_q(
              "INSERT INTO rec (mot,mnt,dt) VALUES (?,?,?)",
              (f"Complément {f_cli.value}", diff, str(datetime.date.today())),
          )
        db_q(
            "UPDATE cmd SET cli=?,tel=?,mod=?,mes=?,prix=?,av=?,dliv=? WHERE id=?",
            vals + (edit_id,),
        )
        edit_id = None
      else:
        db_q(
            "INSERT INTO cmd (cli,tel,mod,mes,prix,av,dliv,stat,nouv) VALUES"
            " (?,?,?,?,?,?,?,'En cours',1)",
            vals,
        )
        if float(f_av.value or 0) > 0:
          db_q(
              "INSERT INTO rec (mot,mnt,dt) VALUES (?,?,?)",
              (f"Avance {f_cli.value} ({f_mod.value})", float(f_av.value), str(datetime.date.today())),
          )
      for f in (f_cli, f_tel, f_mod, f_mes, f_prix, f_av):
        f.value = ""
      nav("cmd")
      refresh()

  def save_dep(e):
    if f_mot.value and f_mnt.value:
      db_q(
          "INSERT INTO dep (mot,mnt,dt) VALUES (?,?,?)",
          (f_mot.value, float(f_mnt.value), str(datetime.date.today())),
      )
      f_mot.value = f_mnt.value = ""
      refresh()

  def save_cat(e):
    if c_ti.value and c_pr.value:
      db_q(
          "INSERT INTO cat (ti,pr,de,im) VALUES (?,?,?,?)",
          (
              c_ti.value,
              float(c_pr.value),
              c_de.value,
              c_im.value.strip().strip('"'),
          ),
      )
      c_ti.value = c_pr.value = c_de.value = c_im.value = ""
      refresh()

  b_reset = ft.Button(
      content="Nouveau mois (Remettre caisse à 0)",
      bgcolor="#555555",
      color="white",
  )

  def reset_caisse(e):
    if b_reset.content == "Nouveau mois (Remettre caisse à 0)":
      b_reset.content = "⚠️ Confirmer la remise à 0 ?"
      b_reset.bgcolor = "#C62828"
    else:
      db_q("DELETE FROM dep")
      db_q("DELETE FROM rec")
      db_q("DELETE FROM cmd WHERE stat='Livré'")
      db_q("UPDATE cmd SET nouv=0")
      b_reset.content = "Nouveau mois (Remettre caisse à 0)"
      b_reset.bgcolor = "#555555"
      refresh()
    page.update()

  b_reset.on_click = reset_caisse

  def export_pdf(e):
    def clean(s):
      return str(s or "").encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Bandeau d'en-tête élégant (Vert Nizoryah)
    pdf.set_fill_color(0, 121, 107)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_y(8)
    pdf.cell(0, 8, "NIZORYAH COUTURE", ln=True, align="C")
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(0, 6, f"Fianarantsoa, Madagascar  |  Rapport du {datetime.date.today()}", ln=True, align="C")
    pdf.ln(14)

    # Encart Résumé Financier (4 colonnes)
    pdf.set_text_color(0, 121, 107)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. BILAN FINANCIER & ACTIVITE", ln=True)
    pdf.set_fill_color(224, 242, 241)
    pdf.set_draw_color(0, 121, 107)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 10)
    w_box = 47.5
    pdf.cell(w_box, 10, f"Recettes : {t_rev.value} Ar", border=1, align="C", fill=True)
    pdf.cell(w_box, 10, f"Depenses : {t_dep.value} Ar", border=1, align="C", fill=True)
    pdf.cell(w_box, 10, f"Solde : {t_ben.value} Ar", border=1, align="C", fill=True)
    pdf.cell(w_box, 10, f"Clients : {t_cli.value}", border=1, align="C", fill=True, ln=True)
    pdf.ln(8)

    # Fonction utilitaire pour dessiner un tableau propre
    def draw_table(title, headers, widths, rows, header_rgb):
      pdf.set_text_color(*header_rgb)
      pdf.set_font("Helvetica", "B", 12)
      pdf.cell(0, 8, title, ln=True)
      pdf.set_fill_color(*header_rgb)
      pdf.set_text_color(255, 255, 255)
      pdf.set_font("Helvetica", "B", 9)
      for h, w in zip(headers, widths):
        pdf.cell(w, 7, clean(h), border=1, align="C", fill=True)
      pdf.ln()
      pdf.set_text_color(40, 40, 40)
      pdf.set_font("Helvetica", "", 9)
      if not rows:
        pdf.cell(sum(widths), 7, "Aucune donnee enregistree.", border=1, align="C", ln=True)
      for idx, r in enumerate(rows):
        pdf.set_fill_color(248, 250, 250) if idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
        for val, w in zip(r, widths):
          pdf.cell(w, 7, clean(val)[:42], border=1, fill=True)
        pdf.ln()
      pdf.ln(6)

    # Tableau 2 : Entrées d'argent
    rec_rows = [(dt, m, f"+{mt:.0f} Ar") for m, mt, dt in db_q("SELECT mot,mnt,dt FROM rec ORDER BY id DESC", fetch=True)]
    draw_table("2. HISTORIQUE DES ENTREES (RECETTES)", ["Date", "Description", "Montant"], [30, 120, 40], rec_rows, (46, 125, 50))

    # Tableau 3 : Dépenses
    dep_rows = [(dt, m, f"-{mt:.0f} Ar") for m, mt, dt in db_q("SELECT mot,mnt,dt FROM dep ORDER BY id DESC", fetch=True)]
    draw_table("3. HISTORIQUE DES DEPENSES", ["Date", "Motif", "Montant"], [30, 120, 40], dep_rows, (198, 40, 40))

    # Tableau 4 : Commandes
    cmd_rows = [
        (cli, mod, f"{prix:.0f}", f"{av:.0f}", dliv, stat)
        for cli, mod, prix, av, dliv, stat in db_q("SELECT cli,mod,prix,av,dliv,stat FROM cmd ORDER BY id DESC", fetch=True)
    ]
    draw_table("4. SUIVI DES COMMANDES", ["Client", "Modele", "Total", "Avance", "Livraison", "Statut"], [42, 48, 24, 24, 28, 24], cmd_rows, (0, 121, 107))

    # Pied de page discret
    pdf.set_y(-20)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(130, 130, 130)
    pdf.cell(0, 10, "Document genere automatiquement par l'application Nizoryah Couture", align="C")

    dl_dir = "/storage/emulated/0/Download" if os.path.exists("/storage/emulated/0/Download") else os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(dl_dir, exist_ok=True)
    horodatage = datetime.datetime.now().strftime("%Y-%m-%d_%Hh%M")
    fname = f"Nizoryah_Couture_{horodatage}.pdf"
    pdf.output(os.path.join(dl_dir, fname))

    page.snack_bar = ft.SnackBar(ft.Text(f"PDF élégant téléchargé : {fname}"), bgcolor="#00796B")
    page.snack_bar.open = True
    page.update()

  v_cmd = ft.Column([
      ft.Row(
          [
              ft.Text("Commandes", size=20, weight="bold"),
              ft.Button(
                  content="+ Nouvelle",
                  bgcolor="#00796B",
                  color="white",
                  on_click=new_cmd_form,
              ),
          ],
          alignment="spaceBetween",
      ),
      l_cmd,
  ])

  v_new = ft.Column([
      ft.Text("Commande", size=20, weight="bold"),
      f_cli,
      f_tel,
      f_mod,
      f_mes,
      f_prix,
      f_av,
      f_date,
      ft.Row([
          ft.Button(
              content="Enregistrer",
              bgcolor="#00796B",
              color="white",
              on_click=save_cmd,
          ),
          ft.Button(content="Annuler", on_click=lambda e: nav("cmd")),
      ]),
  ])

  v_cat = ft.Column([
      ft.Text("Catalogue", size=20, weight="bold"),
      c_ti,
      c_pr,
      c_de,
      c_im,
      ft.Button(
          content="Ajouter au catalogue",
          bgcolor="#00796B",
          color="white",
          on_click=save_cat,
      ),
      ft.Divider(),
      l_cat,
  ])

  v_caisse = ft.Column([
      ft.Text("Caisse", size=20, weight="bold"),
      ft.Row(
          [
              ft.Column([ft.Text("Recettes"), t_rev]),
              ft.Column([ft.Text("Dépenses"), t_dep]),
              ft.Column([ft.Text("Solde"), t_ben]),
              ft.Column([ft.Text("Clients"), t_cli]),
          ],
          alignment="spaceAround",
      ),
      ft.Divider(),
      f_mot,
      f_mnt,
      ft.Button(
          content="Ajouter dépense",
          bgcolor="#C62828",
          color="white",
          on_click=save_dep,
      ),
      ft.Divider(),
      ft.Text("Entrées récentes", weight="bold", color="#2E7D32"),
      l_rec,
      ft.Divider(),
      ft.Text("Dépenses récentes", weight="bold", color="#C62828"),
      l_dep,
      ft.Divider(),
      ft.Button(
          content="Télécharger PDF",
          bgcolor="#1565C0",
          color="white",
          on_click=export_pdf,
      ),
      b_reset,
  ])

  zone = ft.Container(content=v_cmd)

  def nav(dest):
    zone.content = {"cmd": v_cmd, "new": v_new, "cat": v_cat, "caisse": v_caisse}[dest]
    page.update()

  page.add(
      ft.Text("Nizoryah Couture", size=22, weight="bold", color="#00796B"),
      ft.Row(
          [
              ft.Button(
                  content="Commandes", on_click=lambda e: nav("cmd"), expand=True
              ),
              ft.Button(
                  content="Catalogue", on_click=lambda e: nav("cat"), expand=True
              ),
              ft.Button(
                  content="Caisse", on_click=lambda e: nav("caisse"), expand=True
              ),
          ],
          spacing=5,
      ),
      ft.Divider(),
      zone,
  )
  refresh()


ft.run(main)
