from kivymd.app import MDApp
from kivy.lang import Builder
from kivymd.uix.pickers import MDTimePicker
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.floatlayout import MDFloatLayout
from kivymd.uix.tab import MDTabsBase
from kivymd.uix.list import ThreeLineAvatarIconListItem, IconLeftWidget
from kivymd.uix.label import MDLabel
from kivy.clock import Clock
import database
from datetime import datetime

# Classes necessárias para as abas funcionarem
class TabPlanejar(MDFloatLayout, MDTabsBase):
    pass

class TabAgenda(MDFloatLayout, MDTabsBase):
    pass

class TabConfig(MDFloatLayout, MDTabsBase):
    pass

KV = '''
MDBoxLayout:
    orientation: 'vertical'
    MDTopAppBar:
        title: "Guardião 2026"
        md_bg_color: app.theme_cls.primary_color
        elevation: 4

    MDTabs:
        id: tabs
        on_tab_switch: app.on_tab_switch(*args)

        TabPlanejar:
            title: "PLANEJAR"
            MDBoxLayout:
                orientation: 'vertical'
                padding: dp(15)
                spacing: dp(8)

                MDTextField:
                    id: nome_tarefa
                    hint_text: "Tarefa (ex: Correr)"
                    mode: "rectangle"

                MDLabel:
                    text: "Dias da semana:"
                    bold: True
                    size_hint_y: None
                    height: dp(30)

                MDGridLayout:
                    id: dias_grid
                    cols: 4
                    size_hint_y: None
                    height: dp(80)

                MDBoxLayout:
                    size_hint_y: None
                    height: dp(50)
                    spacing: dp(10)
                    MDRaisedButton:
                        text: "Início"
                        on_release: app.abrir_relogio("inicio")
                    MDLabel:
                        id: lbl_inicio
                        text: "00:00"
                    MDRaisedButton:
                        text: "Fim"
                        on_release: app.abrir_relogio("fim")
                    MDLabel:
                        id: lbl_fim
                        text: "00:00"

                MDRaisedButton:
                    text: "SALVAR PLANEJAMENTO"
                    pos_hint: {"center_x": .5}
                    size_hint_x: 0.9
                    on_release: app.salvar_semana()
                Widget:

        TabAgenda:
            title: "AGENDA"
            ScrollView:
                MDList:
                    id: lista_view

        TabConfig:
            title: "BLOQUEIO"
            MDBoxLayout:
                orientation: 'vertical'
                padding: dp(20)
                spacing: dp(15)

                MDLabel:
                    text: "Configurar Blacklist"
                    font_style: "H6"

                MDTextField:
                    id: blacklist_input
                    hint_text: "Pacotes (ex: com.instagram.android)"
                    helper_text: "Separe os nomes por vírgula"
                    helper_text_mode: "on_focus"
                    mode: "rectangle"

                MDRaisedButton:
                    text: "SALVAR LISTA DE BLOQUEIO"
                    on_release: app.salvar_blacklist()

                Widget:

    MDBoxLayout:
        size_hint_y: None
        height: dp(40)
        md_bg_color: 0.1, 0.1, 0.1, 1
        MDLabel:
            id: status_foco
            text: "✅ Status: Sistema Ativo"
            halign: "center"
            theme_text_color: "Custom"
            text_color: 0, 1, 0, 1
'''

class GuardiaoApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.theme_style = "Dark"
        self.horarios = {"inicio": "00:00", "fim": "00:00"}
        database.iniciar_db()
        return Builder.load_string(KV)

    def on_start(self):
        # Configuração dos Dias
        dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]
        tab_planejar = self.get_tab('PLANEJAR')
        grid = None
        if tab_planejar:
            ids_tp = getattr(tab_planejar, 'ids', None)
            if ids_tp:
                grid = ids_tp.get('dias_grid')
        for d in dias:
            box = MDBoxLayout(orientation='horizontal', size_hint_y=None, height="40dp")
            check = MDCheckbox(size_hint=(None, None), size=("36dp", "36dp"))
            check.dia_nome = d
            box.add_widget(check)
            box.add_widget(MDLabel(text=d))
            if grid:
                grid.add_widget(box)

        # Carregar Blacklist
        import sqlite3
        conn = sqlite3.connect('guardiao.db')
        c = conn.cursor()
        c.execute("SELECT valor FROM config WHERE chave='blacklist'")
        res = c.fetchone()
        if res:
            tab_bloqueio = self.get_tab('BLOQUEIO')
            if tab_bloqueio:
                ids_tb = getattr(tab_bloqueio, 'ids', None)
                if ids_tb and ids_tb.get('blacklist_input') is not None:
                    ids_tb.get('blacklist_input').text = res[0]
        conn.close()

        self.atualizar_lista()
        Clock.schedule_interval(self.vigilante_foco, 5)

    def abrir_relogio(self, tipo):
        tp = MDTimePicker()
        tp.bind(on_save=lambda i, t: self.set_time(tipo, t))
        tp.open()

    def set_time(self, tipo, time):
        val = time.strftime("%H:%M")
        self.horarios[tipo] = val
        tab_planejar = self.get_tab('PLANEJAR')
        if not tab_planejar:
            return
        ids = getattr(tab_planejar, 'ids', None)
        if not ids:
            return
        lbl_inicio = ids.get('lbl_inicio')
        lbl_fim = ids.get('lbl_fim')
        if tipo == "inicio" and lbl_inicio is not None:
            lbl_inicio.text = val
        elif lbl_fim is not None:
            lbl_fim.text = val

    def salvar_semana(self):
        tab_planejar = self.get_tab('PLANEJAR')
        if not tab_planejar:
            return
        ids = getattr(tab_planejar, 'ids', None)
        if not ids:
            return
        nome_widget = ids.get('nome_tarefa')
        nome = nome_widget.text if nome_widget is not None else ''
        dias_sel = []
        dias_grid = ids.get('dias_grid')
        if dias_grid is not None:
            for box in dias_grid.children:
                for child in box.children:
                    if isinstance(child, MDCheckbox) and child.active:
                        dias_sel.append(child.dia_nome)

        if nome and dias_sel:
            database.adicionar_tarefa(nome, ", ".join(dias_sel), self.horarios["inicio"], self.horarios["fim"])
            self.atualizar_lista()
            ids.nome_tarefa.text = ""

    def atualizar_lista(self):
        tab_agenda = self.get_tab('AGENDA')
        if not tab_agenda:
            return
        ids_ag = getattr(tab_agenda, 'ids', None)
        if not ids_ag:
            return
        container = ids_ag.get('lista_view')
        if container is None:
            return
        container.clear_widgets()
        for row in database.listar_tarefas():
            container.add_widget(ThreeLineAvatarIconListItem(
                text=row[1], secondary_text=row[2], tertiary_text=f"{row[3]} - {row[4]}"))

    def salvar_blacklist(self):
        tab_bloqueio = self.get_tab('BLOQUEIO')
        if not tab_bloqueio:
            return
        ids_tb = getattr(tab_bloqueio, 'ids', None)
        if not ids_tb:
            return
        bl_widget = ids_tb.get('blacklist_input')
        txt = bl_widget.text if bl_widget is not None else ''
        import sqlite3
        conn = sqlite3.connect('guardiao.db')
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO config (chave, valor) VALUES ('blacklist', ?)", (txt,))
        conn.commit()
        conn.close()

    def get_tab(self, title):
        # `get_slides()` retorna uma lista de widgets; buscamos pelo atributo `title`.
        try:
            slides = self.root.ids.tabs.get_slides()
        except Exception:
            return None
        for s in slides:
            if getattr(s, 'title', '').upper() == title.upper():
                return s
        return None

    def vigilante_foco(self, dt):
        agora = datetime.now()
        traducao = {"Mon": "Seg", "Tue": "Ter", "Wed": "Qua", "Thu": "Qui", "Fri": "Sex", "Sat": "Sab", "Sun": "Dom"}
        dia_pt = traducao.get(agora.strftime("%a"))
        hora_agora = agora.strftime("%H:%M")

        tarefas = database.listar_tarefas()
        em_foco = False
        tarefa_nome = ""

        for t in tarefas:
            if dia_pt in t[2] and t[3] <= hora_agora <= t[4]:
                em_foco = True
                tarefa_nome = t[1]
                break

        status = self.root.ids.status_foco
        if em_foco:
            status.text = f"🚨 FOCO ATIVO: {tarefa_nome}"
            status.text_color = (1, 0.3, 0.3, 1)
        else:
            status.text = "✅ Status: Livre"
            status.text_color = (0.3, 1, 0.3, 1)

    def on_tab_switch(self, instance_tabs, instance_tab, instance_tab_label, tab_text):
        self.atualizar_lista()

if __name__ == "__main__":
    GuardiaoApp().run()
