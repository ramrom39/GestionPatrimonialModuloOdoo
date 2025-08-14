
from odoo import models, fields, api, exceptions
from random import randint
from datetime import datetime

# Clase de Exhibiciones Históricas

class Exhibition(models.Model):
    _name = 'exhibiciones_historicas'
    _description = 'Exhibición Histórica'


    computed_id = fields.Char(string='ID', compute='_compute_computed_id', store=True, unique=True)
    name = fields.Char(string='Nombre', required=True)
    description = fields.Text(string='Descripción')
    start_date = fields.Date(string='Fecha de Inicio')
    image = fields.Image(string='Imagen de la exhibición')
    end_date = fields.Date(string='Fecha de Finalización')
    duration = fields.Integer(string='Duración de la Exhibición (días)', compute='_compute_exhibition_duration')
    old= fields.Char(string='Periodo')

    # Relación Many2One-contactos: muchas exposiciones tienen un presentador

    presenters = fields.Many2one('res.users', string='Ponentes')

    # Relación One2Many-eventos: 1 exposicion pueden tener muchos eventos 
    
    events_ids = fields.One2many('eventos_historicos', 'exhibition_id', string='Artefactos')
    
    #   Relación Many2Many-artefactos: muchas exposiciones pueden tener muchos artefactos

    artifacts_ids = fields.Many2many('artefactos_historicos', 'exhibition_artefactos_rel', 'exhibition_id', 'artefacto_id', string='Artefactos')
    
    

    state = fields.Selection([
        ('preparacion', 'En Preparación'),
        ('proceso', 'En Proceso'),
        ('acabada', 'Acabada'),
    ], string='Estado', default='preparacion', compute='_compute_state', store=True)


    @api.depends('start_date', 'name')
    def _compute_computed_id(self):
        for record in self:
            if record.start_date and record.name:
                date_str = record.start_date.strftime('%Y%m%d')
                name_initials = ''.join(word[0].upper() for word in record.name.split() if word)[:3]  # Iniciales del nombre
                unique_number = randint(100, 999)  # Número aleatorio para evitar duplicados

                record.computed_id = f"EXH-{date_str}-{name_initials}-{unique_number}"
            else:
                record.computed_id = "EXH-XXXXXX-XXX"


    @api.depends('start_date', 'end_date')
    @api.onchange('start_date', 'end_date')
    def _compute_state(self):
        now = fields.Datetime.now()
        for record in self:
            state = 'preparacion'  
            if record.start_date:
                start_date_datetime = datetime.combine(record.start_date, datetime.min.time())
                if now >= start_date_datetime:
                    state = 'proceso'

            if record.end_date:
                end_date_datetime = datetime.combine(record.end_date, datetime.min.time())
                if now > end_date_datetime:
                    state = 'acabada'

            record.state = state  

    @api.depends('start_date', 'end_date')
    def _compute_exhibition_duration(self):
        for record in self:
            if record.start_date and record.end_date:
                start_date = fields.Date.from_string(record.start_date)
                end_date = fields.Date.from_string(record.end_date)
                record.duration = (end_date - start_date).days
            else:
                record.duration = 0
                    

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date:
                if record.end_date < record.start_date:
                    raise exceptions.ValidationError(
                        'La fecha de fin no puede ser anterior a la fecha de inicio.'
                    )

                duration = (fields.Date.from_string(record.end_date) - fields.Date.from_string(record.start_date)).days
                if duration < 0:
                    raise exceptions.ValidationError(
                        'La duración de la exhibición no puede ser negativa.'
                    )



# Clase de Eventos Históricos

class Event(models.Model):
    _name = 'eventos_historicos'
    _description = 'Evento Histórico'

    event_id = fields.Char(string='ID del Evento', compute='_compute_event_id', store=True, readonly=True)

    name = fields.Char(string='Nombre del Evento', required=True)
    date = fields.Datetime(string='Fecha del Evento', required=True)
    location = fields.Char(string='Ciudad')
    description = fields.Text(string='Descripción')
    seats= fields.Integer(string='Plazas Disponibles')
    occupied_seats = fields.Float(string='Plazas Ocupadas', compute='_compute_occupied_seats', store=True)

    # Relación Many2Many con res.partner: muchos artefactos pueden tener muchos propietarios

    participants = fields.Many2many('res.partner', string='Participantes')

    # Relación Many2One con exhibiciones

    exhibition_id = fields.Many2one('exhibiciones_historicas', string='Exhibición Relacionada', required=True)
    



    @api.depends('date', 'name')
    def _compute_event_id(self):
        for record in self:
            if record.date:
                date_str = record.date.strftime('%Y%m%d')
                if record.name:
                    event_name_str = record.name[:3].upper()
                else:
                    event_name_str = 'UNK'
                record.event_id = f"EV-{date_str}-{event_name_str}"
                
    @api.depends('participants', 'seats')
    def _compute_occupied_seats(self):
        for record in self:
            if record.seats:
                num_participants= len(record.participants)
                record.occupied_seats = (num_participants / record.seats) * 100
                if record.occupied_seats > 100:
                    raise exceptions.ValidationError('El número de participantes no puede superar el número de plazas disponibles')
            else:
                record.occupied_seats = 0

    @api.onchange('participants')
    def _onchange_participants(self):
        self._compute_occupied_seats()


    @api.constrains('date', 'exhibition_id')
    def _check_event_date_in_exhibition_range(self):
        for event in self:
            if event.exhibition_id and event.exhibition_id.start_date and event.exhibition_id.end_date:
                if not (event.exhibition_id.start_date <= event.date.date() <= event.exhibition_id.end_date):
                    raise exceptions.ValidationError(
                        f'La fecha del evento ({event.date.date()}) debe estar dentro del rango de la exhibición '
                        f'({event.exhibition_id.start_date} - {event.exhibition_id.end_date}).'
                    )


# Clase de Artefactos Históricos

class Artifact(models.Model):
    _name = 'artefactos_historicos'
    _description = 'Artefacto Histórico'

    custom_id = fields.Char(string='ID', compute='_compute_custom_id')
    name = fields.Char(string='Nombre del Artefacto', required=True)
    description = fields.Text(string='Descripción')
    image = fields.Image(string='Imagen del Artefacto')
    date_found = fields.Date(string='Fecha de Descubrimiento')
    value = fields.Monetary(string='Valor Estimado')
    exhibition_ids = fields.Many2many('exhibiciones_historicas', 'exhibition_artefactos_rel', 'artefacto_id', 'exhibition_id', string='Exhibiciones')


    # Relación Many2many con Tipologia

    tipology_ids = fields.Many2many('tipologias_artefactos', 'tipologia_artefactos_rel', 'artefacto_id', 'tipologia_id', string='Tipologías')
    

    # Relación Many2One con res.currency: muchos artefactos pueden tener la misma moneda

    currency_id = fields.Many2one(
        'res.currency',
        string="Moneda",
        default=lambda self: self.env.ref('base.EUR').id 
    )

    material_fabrication = fields.Selection([
        ('piedra', 'Piedra'),
        ('metal', 'Metal'),
        ('ceramica', 'Cerámica'),
        ('madera', 'Madera'),
        ('textil', 'Textil'),
        ('hueso', 'Hueso'),
    ], string='Material de Fabricación', required=True)

    @api.depends('name')
    def _compute_custom_id(self):
        for rec in self:
            if rec.name:
                nombre_prefijo = rec.name[:3].upper()
                numeros_random = ''.join([str(randint(0, 9)) for _ in range(3)])
                rec.custom_id = f"{nombre_prefijo}{numeros_random}"
            else:
                rec.custom_id = ''


# Clase de tipologias de artefactos

class Tipology(models.Model):
    _name = 'tipologias_artefactos'
    _description = 'Tipología de Artefactos'

    name = fields.Char('Nombre', required=True)
    description = fields.Text('Descripción')

    artefacts_ids = fields.Many2many('artefactos_historicos', 'tipologia_artefactos_rel', 'tipologia_id', 'artefacto_id', string='Artefactos')