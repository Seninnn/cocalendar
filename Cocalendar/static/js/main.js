/**
 * COCALENDAR - JavaScript Principal
 * Archivo unificado con toda la funcionalidad del frontend
 * Versión: 2.0.0 | Fecha: 2025-11-14
 * ===================================================
 */

console.log('🚀 CoCalendar JS v2.0.0 cargado');

// ===================================================
// CONFIGURACIÓN GLOBAL
// ===================================================

window.CoCalendar = {
    config: {
        TIPO_EVENTO: {
            DEFINIDO: "D", 
            PROPUESTO: "P"
        },
        FORMSET_PREFIX: "opciones_fecha",
        DEBUG: true
    },
    
    utils: {
        // Obtener token CSRF
        getCsrfToken() {
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.startsWith('csrftoken=')) {
                        cookieValue = decodeURIComponent(cookie.substring(10));
                        break;
                    }
                }
            }
            return cookieValue;
        },
        
        // Log con prefijo
        log(message, type = 'info') {
            if (window.CoCalendar.config.DEBUG) {
                console[type](`[CoCalendar] ${message}`);
            }
        }
    },
    
    modules: {}
};

// ===================================================
// MÓDULO: CALENDARIO
// ===================================================

window.CoCalendar.modules.calendario = {
    
    init() {
        if (!document.getElementById('calendar')) return;
        
        window.CoCalendar.utils.log('Inicializando calendario');
        
        const calendarEl = document.getElementById('calendar');
        const eventFeedUrl = calendarEl.dataset.eventFeedUrl;
        
        const calendar = new FullCalendar.Calendar(calendarEl, {
            // Configuración visual
            initialView: 'dayGridMonth',
            locale: 'es',
            height: 'auto',
            
            headerToolbar: {
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek,timeGridDay'
            },
            
            buttonText: {
                today: 'Hoy',
                month: 'Mes',
                week: 'Semana',
                day: 'Día'
            },
            
            // Fuente de eventos
            events: {
                url: eventFeedUrl,
                method: 'GET',
                failure: function(error) {
                    console.error('Error al cargar eventos:', error);
                }
            },
            
            // Interacciones
            eventClick: function(info) {
                if (info.event.url) {
                    window.location.href = info.event.url;
                    info.jsEvent.preventDefault();
                }
            },
            
            // Estilos
            eventDisplay: 'block',
            eventColor: 'var(--color-pill-dark)',
            eventTextColor: 'var(--color-white)'
        });
        
        calendar.render();
        window.CoCalendar.utils.log('Calendario inicializado correctamente');
    }
};

// ===================================================
// MÓDULO: EVENTOS FORM
// ===================================================

window.CoCalendar.modules.eventoForm = {
    
    contadorOpciones: 0,
    initialized: false,  // Flag para prevenir múltiples inicializaciones
    
    init() {
        if (!document.getElementById('evento-form')) {
            console.log('⚪ Formulario de eventos no encontrado, saltando inicialización');
            return;
        }
        
        if (this.initialized) {
            console.log('⚠️ Módulo eventoForm ya inicializado, saltando...');
            return;
        }
        
        console.log('🚀 Inicializando formulario de eventos...');
        
        this.setupTypeToggle();
        this.setupFormsetHandlers();
        this.setupInitialState();
        
        this.initialized = true;
        console.log('✅ Formulario de eventos inicializado correctamente');
    },
    
    setupTypeToggle() {
        const tipoField = document.getElementById('id_tipo');
        if (!tipoField) return;
        
        // Agregar evento change
        tipoField.addEventListener('change', () => {
            console.log('🔄 Tipo de evento cambiado a:', tipoField.value);
            this.toggleSections();
        });
        
        // Ejecutar inmediatamente para establecer estado inicial
        this.toggleSections(); 
    },
    
    toggleSections() {
        const tipoField = document.getElementById('id_tipo');
        const definidoContainer = document.getElementById('fechas-definidas-container');
        const sugeridoContainer = document.getElementById('opciones-sugeridas-container');
        const limiteVotacionField = document.getElementById('limite-votacion-field');
        
        if (!tipoField) {
            console.warn('⚠️ Campo tipo no encontrado');
            return;
        }
        
        const selectedType = tipoField.value;
        console.log('📊 Tipo seleccionado:', selectedType);
        
        // Ocultar todos inicialmente con transición suave
        [definidoContainer, sugeridoContainer].forEach(container => {
            if (container) {
                container.style.transition = 'opacity 0.3s ease, max-height 0.3s ease';
            }
        });
        
        if (selectedType === window.CoCalendar.config.TIPO_EVENTO.DEFINIDO) {
            console.log('✅ Mostrando sección de fecha única');
            if (definidoContainer) {
                definidoContainer.style.display = 'block';
                definidoContainer.style.opacity = '1';
                definidoContainer.style.maxHeight = 'none';
            }
            if (sugeridoContainer) {
                sugeridoContainer.style.opacity = '0';
                sugeridoContainer.style.maxHeight = '0';
                setTimeout(() => {
                    sugeridoContainer.style.display = 'none';
                }, 300);
            }
            if (limiteVotacionField) {
                limiteVotacionField.style.display = 'none';
            }
            
        } else if (selectedType === window.CoCalendar.config.TIPO_EVENTO.PROPUESTO) {
            console.log('✅ Mostrando sección de opciones sugeridas');
            if (definidoContainer) {
                definidoContainer.style.opacity = '0';
                definidoContainer.style.maxHeight = '0';
                setTimeout(() => {
                    definidoContainer.style.display = 'none';
                }, 300);
            }
            if (sugeridoContainer) {
                sugeridoContainer.style.display = 'block';
                sugeridoContainer.style.opacity = '1';
                sugeridoContainer.style.maxHeight = 'none';
            }
            if (limiteVotacionField) {
                limiteVotacionField.style.display = 'block';
            }
            
        } else {
            console.log('⚪ Ocultando todas las secciones (no hay tipo seleccionado)');
            // No hay tipo seleccionado, ocultar todo
            if (definidoContainer) {
                definidoContainer.style.opacity = '0';
                setTimeout(() => {
                    definidoContainer.style.display = 'none';
                }, 300);
            }
            if (sugeridoContainer) {
                sugeridoContainer.style.opacity = '0';
                setTimeout(() => {
                    sugeridoContainer.style.display = 'none';
                }, 300);
            }
            if (limiteVotacionField) {
                limiteVotacionField.style.display = 'none';
            }
        }
    },
    
    setupFormsetHandlers() {
        const addButton = document.getElementById('add-opcion-btn');
        const totalFormsInput = document.querySelector('input[name$="TOTAL_FORMS"]');
        
        if (!addButton) {
            console.log('⚪ Botón de agregar opciones no encontrado');
            return;
        }
        
        // Verificar si ya tiene event listener para evitar duplicados
        if (addButton.hasAttribute('data-listener-added')) {
            console.log('⚠️ Event listener ya existe en el botón, saltando...');
            return;
        }
        
        // Inicializar contador con formularios existentes
        if (totalFormsInput) {
            this.contadorOpciones = parseInt(totalFormsInput.value) || 0;
            console.log('📊 Contador inicial de formularios:', this.contadorOpciones);
        }
        
        addButton.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation(); // Prevenir propagación de eventos
            console.log('🔄 Botón de agregar clickeado');
            this.addFormsetOption();
        });
        
        // Marcar que ya tiene listener
        addButton.setAttribute('data-listener-added', 'true');
        console.log('✅ Event listener agregado al botón');
    },
    
    addFormsetOption() {
        // Prevenir múltiples ejecuciones simultáneas
        if (this._adding) {
            console.log('⚠️ Ya se está agregando una opción, ignorando...');
            return;
        }
        this._adding = true;
        
        const container = document.getElementById('formset-container');
        const totalFormsInput = document.querySelector('input[name$="TOTAL_FORMS"]');
        const template = document.getElementById('empty-form-template');
        
        if (!container || !totalFormsInput || !template) {
            console.error('  Elementos necesarios no encontrados para agregar opción');
            alert('Error: No se pueden agregar más opciones');
            this._adding = false;
            return;
        }
        
        console.log('➕ Agregando nueva opción de fecha... Contador actual:', this.contadorOpciones);
        
        // Usar el template definido en el HTML
        const newFormHtml = template.innerHTML
            .replace(/__prefix__/g, this.contadorOpciones)
            .replace(/__new_id__/g, this.contadorOpciones + 1);
        
        const newFormDiv = document.createElement('div');
        newFormDiv.innerHTML = newFormHtml;
        newFormDiv.setAttribute('data-form-index', this.contadorOpciones);
        
        container.appendChild(newFormDiv);
        
        // Actualizar contador
        this.contadorOpciones++;
        totalFormsInput.value = this.contadorOpciones;
        
        console.log('✅ Nueva opción agregada. Total actual:', this.contadorOpciones);
        
        // Hacer scroll suave hacia el nuevo elemento
        setTimeout(() => {
            newFormDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            this._adding = false; // Liberar el flag
        }, 100);
    },
    
    removeFormsetOption(button) {
        console.log('🗑️ Eliminando opción de fecha...');
        
        const formItem = button.closest('.formset-item');
        const totalFormsInput = document.querySelector('input[name$="TOTAL_FORMS"]');
        
        if (formItem) {
            // Animación de salida
            formItem.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
            formItem.style.opacity = '0';
            formItem.style.transform = 'translateX(-20px)';
            
            setTimeout(() => {
                formItem.remove();
                this.updateFormCount();
                console.log('✅ Opción eliminada. Total restante:', this.contadorOpciones);
            }, 300);
        }
    },
    
    updateFormCount() {
        const totalFormsInput = document.querySelector('input[name$="TOTAL_FORMS"]');
        const formItems = document.querySelectorAll('#formset-container .formset-item');
        
        if (totalFormsInput) {
            this.contadorOpciones = formItems.length;
            totalFormsInput.value = this.contadorOpciones;
            console.log('📊 Contador actualizado a:', this.contadorOpciones);
        }
    },
    
    setupInitialState() {
        // Configurar estado inicial según el valor actual
        this.toggleSections();
    }
};

// ===================================================
// MÓDULO: ENCUESTAS FORM
// ===================================================

window.CoCalendar.modules.encuestaForm = {
    
    init() {
        console.log('🔧 Verificando si existe formulario de encuesta...');
        const form = document.getElementById('encuesta-form');
        
        if (!form) {
            console.log('⚪ Formulario de encuesta no encontrado');
            return;
        }
        
        console.log('✅ Formulario de encuesta encontrado, configurando...');
        window.CoCalendar.utils.log('Inicializando formulario de encuestas');
        
        this.setupFormsetHandlers();
    },
    
    setupFormsetHandlers() {
        console.log('🔧 Configurando handlers del formset...');
        const addButton = document.getElementById('add-option');
        
        if (!addButton) {
            console.error('  Botón add-option no encontrado');
            return;
        }
        
        console.log('✅ Botón encontrado, agregando listener');
        addButton.addEventListener('click', (e) => {
            e.preventDefault();
            console.log('🖱️ Click en botón añadir opción detectado');
            this.addTextOption();
        });
    },
    
    addTextOption() {
        console.log('🔧 === INICIO addTextOption ===');
        
        // Buscar elementos uno por uno
        const wrapper = document.getElementById('formset-container');
        console.log('🔧 Formset container:', wrapper);
        
        const container = document.getElementById('opciones-container');
        console.log('🔧 Opciones container:', container);
        
        const templateElement = document.getElementById('empty_texto_form_template');
        console.log('🔧 Template element:', templateElement);
        
        if (templateElement) {
            console.log('🔧 Contenido del template:', templateElement.innerHTML);
        }
        
        const managementForm = wrapper?.querySelector('input[name="opciones-TOTAL_FORMS"]');
        console.log('🔧 Management form (prefijo opciones):', managementForm);
        
        if (managementForm) {
            console.log('🔧 Valor actual TOTAL_FORMS:', managementForm.value);
        }
        
        // Validar elementos críticos
        if (!wrapper) {
            console.error('  No se encontró formset-container');
            alert('Error: No se encontró el contenedor del formulario');
            return;
        }
        
        if (!opcionesContainer) {
            console.error('  No se encontró opciones-container');
            alert('Error: No se encontró el contenedor de opciones');
            return;
        }
        
        if (!emptyTemplate) {
            console.error('  No se encontró el template vacío');
            alert('Error: No se encontró la plantilla para nuevas opciones');
            return;
        }
        
        if (!managementForm) {
            console.error('  No se encontró el formulario de gestión');
            alert('Error: No se encontró el formulario de gestión');
            return;
        }
        
        // Procesar la adición
        const currentCount = parseInt(managementForm.value) || 0;
        console.log('🔧 Total actual de formularios:', currentCount);
        
        let emptyFormHtml = templateElement.innerHTML.trim();
        console.log('🔧 HTML del template antes de reemplazar:', emptyFormHtml);
        
        // Reemplazar tanto __prefix__ como opciones-__prefix__
        const newForm = emptyFormHtml
            .replace(/__prefix__/g, currentCount)
            .replace(/opciones-__prefix__/g, `opciones-${currentCount}`);
        console.log('🔧 HTML después de reemplazar:', newForm);
        
        // Insertar el nuevo formulario
        container.insertAdjacentHTML('beforeend', newForm);
        managementForm.value = currentCount + 1;
        
        console.log('✅ Nueva opción agregada exitosamente');
        console.log('🔧 Nuevo total:', managementForm.value);
        console.log('🔧 === FIN addTextOption ===');
        
        window.CoCalendar.utils.log(`Opción de texto agregada. Total: ${currentCount + 1}`);
    }
};

// ===================================================
// MÓDULO: NOTIFICACIONES
// ===================================================

window.CoCalendar.modules.notificaciones = {
    
    init() {
        if (!document.querySelector('.notification-item')) return;
        
        window.CoCalendar.utils.log('Inicializando módulo de notificaciones');
        
        this.setupEventHandlers();
    },
    
    setupEventHandlers() {
        // Botones individuales
        document.querySelectorAll('.mark-read-btn').forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                const notifId = button.getAttribute('data-id');
                this.markAsRead(notifId, button);
            });
        });
        
        // Formulario "marcar todas"
        const markAllForm = document.getElementById('mark-all-form');
        if (markAllForm) {
            markAllForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.markAsRead('all');
            });
        }
    },
    
    async markAsRead(notifId, elementToRemove = null) {
        const markReadUrl = document.querySelector('[data-mark-read-url]')?.dataset.markReadUrl;
        
        if (!markReadUrl) {
            console.error('URL de marcar como leída no encontrada');
            return;
        }
        
        try {
            const formData = new FormData();
            formData.append('id', notifId);
            
            const response = await fetch(markReadUrl, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': window.CoCalendar.utils.getCsrfToken()
                },
                body: formData
            });
            
            const data = await response.json();
            
            if (data.status === 'ok') {
                if (elementToRemove && notifId !== 'all') {
                    elementToRemove.closest('.notification-item').remove();
                } else {
                    window.location.reload();
                }
            } else {
                console.error('Error de la API:', data.message);
                alert('Error al marcar como leído: ' + data.message);
            }
            
        } catch (error) {
            console.error('Error de red/servidor:', error);
            alert('Error al procesar la solicitud');
        }
    }
};

// ===================================================
// INICIALIZACIÓN PRINCIPAL
// ===================================================

document.addEventListener('DOMContentLoaded', function() {
    window.CoCalendar.utils.log('DOM cargado, inicializando módulos...');
    
    // Inicializar todos los módulos
    Object.values(window.CoCalendar.modules).forEach(module => {
        if (typeof module.init === 'function') {
            module.init();
        }
    });
    
    window.CoCalendar.utils.log('Todos los módulos inicializados');
});

// ===================================================
// FUNCIONES GLOBALES (COMPATIBILIDAD)
// ===================================================

// Para compatibilidad con templates existentes
window.updateFormCount = () => {
    if (window.CoCalendar.modules.eventoForm) {
        window.CoCalendar.modules.eventoForm.updateFormCount();
    }
};

window.agregarOpcion = () => {
    if (window.CoCalendar.modules.eventoForm) {
        window.CoCalendar.modules.eventoForm.addFormsetOption();
    }
};

window.eliminarOpcion = (button) => {
    if (window.CoCalendar.modules.eventoForm) {
        window.CoCalendar.modules.eventoForm.removeFormsetOption(button);
    }
};

console.log('✅ CoCalendar JS completamente cargado');