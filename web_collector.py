"""
Web Collector Module for IndianCulture AI.
Acts as an autonomous cultural research agent to collect, download,
validate, organize, and record authentic Indian cultural PDF documents
from official sources (UNESCO, NIOS, NCERT, Ministry of Education/Culture).
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
import requests
import urllib3

import config
from utils.source_validator import validate_pdf_file

# Suppress insecure SSL warnings for government portal certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Official Curated Registry of Authentic Indian Cultural Documents
OFFICIAL_DOCUMENT_REGISTRY = [
    # ==========================================
    # CATEGORY: FESTIVALS
    # ==========================================
    {
        "doc_id": "festivals_nios_fairs_and_festivals",
        "title": "Fairs and Festivals of India",
        "category": "festivals",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.19.pdf",
        "filename": "fairs_and_festivals_of_india.pdf",
        "description": "Comprehensive study of Diwali, Holi, Dussehra, Pongal, Onam, Bihu, Eid, Christmas, and regional fairs."
    },
    # ==========================================
    # CATEGORY: DANCE AND MUSIC
    # ==========================================
    {
        "doc_id": "dance_music_nios_performing_arts",
        "title": "Performing Arts: Music, Dance and Drama of India",
        "category": "dance_and_music",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.13.pdf",
        "filename": "performing_arts_music_dance_drama.pdf",
        "description": "Classical dance forms (Bharatanatyam, Kathakali, Kathak, Odissi), Hindustani & Carnatic music, and folk theatre."
    },
    # ==========================================
    # CATEGORY: LANGUAGES AND LITERATURE
    # ==========================================
    {
        "doc_id": "languages_nios_languages_lit_1",
        "title": "Indian Languages and Literature - Classical & Ancient",
        "category": "languages",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.06.pdf",
        "filename": "indian_languages_and_literature_classical.pdf",
        "description": "Sanskrit literature, Vedic corpus, Epics (Ramayana & Mahabharata), Pali, and Prakrit."
    },
    {
        "doc_id": "languages_nios_languages_lit_2",
        "title": "Indian Languages and Literature - Modern & Regional",
        "category": "languages",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.07.pdf",
        "filename": "indian_languages_and_literature_modern.pdf",
        "description": "Modern Indian languages including Hindi, Kannada, Tamil, Telugu, Bengali, Urdu, Marathi, and regional literature."
    },
    # ==========================================
    # CATEGORY: RELIGIONS AND PHILOSOPHIES
    # ==========================================
    {
        "doc_id": "religions_nios_ancient_religion_philosophy",
        "title": "Religion and Philosophy in Ancient India",
        "category": "religions",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.09.pdf",
        "filename": "religion_and_philosophy_ancient_india.pdf",
        "description": "Vedic religion, Upanishadic philosophy, Hinduism, Buddhism, and Jainism."
    },
    {
        "doc_id": "religions_nios_medieval_religion_bhakti_sufi",
        "title": "Religion and Philosophy in Medieval India - Bhakti & Sufism",
        "category": "religions",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.10.pdf",
        "filename": "religion_and_philosophy_medieval_india.pdf",
        "description": "Bhakti movement, Sufi traditions, Sikhism, Ramanuja, Kabir, Guru Nanak, and syncretic culture."
    },
    {
        "doc_id": "religions_nios_modern_reform_movements",
        "title": "Religious Reform Movements in Modern India",
        "category": "religions",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.11.pdf",
        "filename": "religious_reform_movements_modern_india.pdf",
        "description": "Brahmo Samaj, Arya Samaj, Ramakrishna Mission, Theosophical Society, and modern socio-religious awakening."
    },
    {
        "doc_id": "religions_ncert_kinship_caste_vedic",
        "title": "Kinship, Caste and Class: Early Societies & Vedic Traditions",
        "category": "religions",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kehs103.pdf",
        "filename": "kinship_caste_vedic_traditions.pdf",
        "description": "Social traditions, dharma, Mahabharata cultural analysis, and ancient Indian philosophical worldview."
    },
    {
        "doc_id": "religions_ncert_buddhism_jainism_sanchi",
        "title": "Thinkers, Beliefs and Buildings: Cultural Developments in Buddhism & Jainism",
        "category": "religions",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kehs104.pdf",
        "filename": "buddhism_jainism_sanchi_stupa.pdf",
        "description": "Detailed teachings of Buddha, Mahavira, Buddhist Sangha, Jain ethics, and Sanchi Stupa architecture."
    },
    {
        "doc_id": "religions_ncert_bhakti_sufi_traditions",
        "title": "Bhakti-Sufi Religious Traditions in India",
        "category": "religions",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/lehs102.pdf",
        "filename": "bhakti_sufi_religious_traditions.pdf",
        "description": "Alvars, Nayanars, Virashaiva tradition of Karnataka, Kabir, Mirabai, Chishti Sufis, and Guru Granth Sahib."
    },
    # ==========================================
    # CATEGORY: INDIAN HISTORY
    # ==========================================
    {
        "doc_id": "history_ncert_harappan_civilisation",
        "title": "Bricks, Beads and Bones: The Harappan / Indus Valley Civilisation",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kehs101.pdf",
        "filename": "harappan_indus_valley_civilisation.pdf",
        "description": "Archaeological discovery, urban town planning, crafts, trade, seals, and culture of the Indus Valley."
    },
    {
        "doc_id": "history_ncert_early_states_mauryan_gupta",
        "title": "Kings, Farmers and Towns: Early States and Economies (Mauryan & Gupta Empires)",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kehs102.pdf",
        "filename": "early_states_mauryan_gupta_empires.pdf",
        "description": "Sixteen Mahajanapadas, Mauryan Empire administration, Ashokan edicts, and Gupta period golden age."
    },
    {
        "doc_id": "history_ncert_mauryan_art",
        "title": "Arts of the Mauryan Period",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kefa103.pdf",
        "filename": "arts_of_the_mauryan_period.pdf",
        "description": "Ashokan pillars, Lion Capital of Sarnath, Yaksha and Yakshini sculptures, and rock-cut caves."
    },
    {
        "doc_id": "history_ncert_travellers_medieval_india",
        "title": "Through the Eyes of Travellers: Perceptions of Society in Medieval India",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/lehs101.pdf",
        "filename": "travellers_perceptions_medieval_india.pdf",
        "description": "Accounts of Al-Biruni on Indian culture and science, Ibn Battuta on Indian cities, and Bernier."
    },
    {
        "doc_id": "history_ncert_vijayanagara_hampi",
        "title": "An Imperial Capital: Vijayanagara (Hampi)",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/lehs103.pdf",
        "filename": "imperial_capital_vijayanagara_hampi.pdf",
        "description": "Founding of Vijayanagara, Krishnadevaraya, sacred centre, royal centre, Virupaksha temple, and water systems."
    },
    {
        "doc_id": "history_ncert_mughal_empire_society",
        "title": "Peasants, Zamindars and the State: Agrarian Society & Mughal Empire",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/lehs104.pdf",
        "filename": "mughal_empire_agrarian_society.pdf",
        "description": "Mughal administration, Ain-i-Akbari, rural culture, land revenue, and cultural life."
    },
    {
        "doc_id": "history_ncert_1857_revolt",
        "title": "Rebels and the Raj: The 1857 Revolt and its Cultural Representations",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/lehs202.pdf",
        "filename": "revolt_of_1857_indian_freedom_struggle.pdf",
        "description": "The first war of Indian independence, leaders, cultural resistance, and colonial aftermath."
    },
    {
        "doc_id": "history_ncert_mahatma_gandhi_freedom",
        "title": "Mahatma Gandhi and the Nationalist Movement",
        "category": "history",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/lehs203.pdf",
        "filename": "mahatma_gandhi_nationalist_movement.pdf",
        "description": "Non-Cooperation Movement, Salt Satyagraha, Quit India Movement, and freedom struggle."
    },
    {
        "doc_id": "history_nios_ancient_india",
        "title": "Ancient India - Civilization, Culture and Evolution",
        "category": "history",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.03.pdf",
        "filename": "ancient_india_civilization_culture.pdf",
        "description": "Paleolithic to Harappan, Vedic period, epic age, and early empires."
    },
    {
        "doc_id": "history_nios_medieval_india",
        "title": "Medieval India - Synthesizing Traditions and Cultural Evolution",
        "category": "history",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.04.pdf",
        "filename": "medieval_india_cultural_evolution.pdf",
        "description": "Cultural developments under Delhi Sultanate, Cholas, Vijayanagara, and Mughals."
    },
    {
        "doc_id": "history_nios_modern_india",
        "title": "Modern India - Renaissance, Freedom Struggle and Nationalism",
        "category": "history",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.05.pdf",
        "filename": "modern_india_freedom_struggle.pdf",
        "description": "Colonial impact, socio-cultural renaissance, and national liberation movement."
    },
    {
        "doc_id": "history_nios_spread_culture_abroad",
        "title": "Spread of Indian Culture Abroad",
        "category": "history",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.20.pdf",
        "filename": "spread_of_indian_culture_abroad.pdf",
        "description": "Cultural exchange with Southeast Asia (Angkor Wat, Borobudur), Central Asia, China, and trade routes."
    },
    # ==========================================
    # CATEGORY: ART AND CULTURE
    # ==========================================
    {
        "doc_id": "art_nios_culture_introduction",
        "title": "Culture: An Introduction to Concept and Components",
        "category": "art_and_culture",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.01.pdf",
        "filename": "culture_an_introduction_concept.pdf",
        "description": "Fundamental aspects of culture, heritage, civilization, material and non-material culture."
    },
    {
        "doc_id": "art_nios_indian_culture_characteristics",
        "title": "Indian Culture - Characteristics, Continuity and Diversity",
        "category": "art_and_culture",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.02.pdf",
        "filename": "indian_culture_characteristics_diversity.pdf",
        "description": "Unity in diversity, composite culture, synthesis, tolerance, and spiritual dimensions."
    },
    {
        "doc_id": "art_nios_indian_painting",
        "title": "Indian Painting: Ancient Murals to Traditional Folk Styles",
        "category": "art_and_culture",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.12.pdf",
        "filename": "indian_painting_murals_and_folk.pdf",
        "description": "Rock art, Ajanta murals, miniature traditions (Mughal, Rajasthani, Pahari), and folk art (Madhubani, Warli)."
    },
    {
        "doc_id": "art_ncert_later_mural_traditions",
        "title": "Later Mural Traditions of India: Ajanta, Ellora and Badami",
        "category": "art_and_culture",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kefa105.pdf",
        "filename": "later_mural_traditions_ajanta_ellora.pdf",
        "description": "Ajanta fresco techniques, Ellora wall paintings, Sittanavasal, and Kerala mural tradition."
    },
    {
        "doc_id": "art_ncert_indian_bronze_sculpture",
        "title": "Indian Bronze Sculpture and Chola Icons",
        "category": "art_and_culture",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kefa107.pdf",
        "filename": "indian_bronze_sculpture_chola.pdf",
        "description": "Cire-perdue (lost wax) casting process, Chola Nataraja bronze icon, and regional bronze traditions."
    },
    # ==========================================
    # CATEGORY: MONUMENTS AND HERITAGE
    # ==========================================
    {
        "doc_id": "monuments_nios_indian_architecture",
        "title": "Indian Architecture: Rock-Cut, Temple and Indo-Islamic Styles",
        "category": "monuments",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.14.pdf",
        "filename": "indian_architecture_styles_evolution.pdf",
        "description": "Evolution of caves, Nagara, Dravida, and Vesara temples, forts, palaces, and Indo-Islamic monuments."
    },
    {
        "doc_id": "monuments_ncert_temple_architecture",
        "title": "Temple Architecture and Sculpture of India",
        "category": "monuments",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kefa106.pdf",
        "filename": "temple_architecture_and_sculpture.pdf",
        "description": "Detailed architectural study of Nagara, Dravida, Vesara, Khajuraho, Konark Sun Temple, and Chola temples."
    },
    {
        "doc_id": "monuments_ncert_post_mauryan_art",
        "title": "Post-Mauryan Trends in Indian Art and Architecture",
        "category": "monuments",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kefa104.pdf",
        "filename": "post_mauryan_art_and_architecture.pdf",
        "description": "Gandhara and Mathura schools of art, Sanchi and Bharhut stupas, and Karla rock-cut caves."
    },
    {
        "doc_id": "monuments_ncert_indo_islamic_architecture",
        "title": "Aspects of Indo-Islamic Architecture in India",
        "category": "monuments",
        "publisher": "NCERT (Ministry of Education, Govt of India)",
        "url": "https://ncert.nic.in/textbook/pdf/kefa108.pdf",
        "filename": "indo_islamic_architecture_taj_qutub.pdf",
        "description": "Imperial style (Qutub Minar), provincial styles, Mughal architecture (Taj Mahal, Red Fort), and Gol Gumbaz."
    },
    {
        "doc_id": "monuments_unesco_taj_mahal",
        "title": "UNESCO Advisory Body Evaluation: Taj Mahal",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/252.pdf",
        "filename": "unesco_taj_mahal_evaluation.pdf",
        "description": "Official evaluation monograph on architectural integrity, craftsmanship, and heritage conservation of the Taj Mahal."
    },
    {
        "doc_id": "monuments_unesco_hampi",
        "title": "UNESCO Advisory Body Evaluation: Group of Monuments at Hampi",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/241.pdf",
        "filename": "unesco_hampi_monuments_evaluation.pdf",
        "description": "Official evaluation of Vijayanagara capital ruins at Hampi, Virupaksha temple, Vittala complex, and landscape."
    },
    {
        "doc_id": "monuments_unesco_ajanta_caves",
        "title": "UNESCO Advisory Body Evaluation: Ajanta Caves",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/242.pdf",
        "filename": "unesco_ajanta_caves_evaluation.pdf",
        "description": "Rock-cut Buddhist cave monuments of Ajanta dating from 2nd century BCE to 6th century CE, paintings and sculptures."
    },
    {
        "doc_id": "monuments_unesco_ellora_caves",
        "title": "UNESCO Advisory Body Evaluation: Ellora Caves",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/243.pdf",
        "filename": "unesco_ellora_caves_evaluation.pdf",
        "description": "34 rock-cut temples representing Buddhism, Hinduism, and Jainism, featuring the monolithic Kailash Temple."
    },
    {
        "doc_id": "monuments_unesco_konark_sun_temple",
        "title": "UNESCO Advisory Body Evaluation: Sun Temple at Konark",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/246.pdf",
        "filename": "unesco_konark_sun_temple_evaluation.pdf",
        "description": "13th-century chariot temple of Surya at Konark, Kalinga architectural style, colossal wheels, and stone reliefs."
    },
    {
        "doc_id": "monuments_unesco_mahabalipuram",
        "title": "UNESCO Advisory Body Evaluation: Monuments at Mahabalipuram",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/249.pdf",
        "filename": "unesco_mahabalipuram_monuments_evaluation.pdf",
        "description": "7th-8th century Pallava rock sanctuaries, rathas, Shore Temple, and open-air bas-relief of Descent of the Ganges."
    },
    {
        "doc_id": "monuments_unesco_chola_temples",
        "title": "UNESCO Advisory Body Evaluation: Great Living Chola Temples",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/250.pdf",
        "filename": "unesco_great_living_chola_temples_evaluation.pdf",
        "description": "Dravidian architecture of Brihadisvara Temple at Thanjavur, Gangaikondacholapuram, and Airavatesvara at Darasuram."
    },
    {
        "doc_id": "monuments_unesco_fatehpur_sikri",
        "title": "UNESCO Advisory Body Evaluation: Fatehpur Sikri",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/255.pdf",
        "filename": "unesco_fatehpur_sikri_evaluation.pdf",
        "description": "Akbar's capital city, Buland Darwaza, Jama Masjid, Tomb of Salim Chishti, and Panch Mahal."
    },
    {
        "doc_id": "monuments_unesco_khajuraho",
        "title": "UNESCO Advisory Body Evaluation: Khajuraho Group of Monuments",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/383.pdf",
        "filename": "unesco_khajuraho_monuments_evaluation.pdf",
        "description": "Chandela dynasty Nagara-style temples at Khajuraho, Kandariya Mahadeva, and medieval sculpture."
    },
    {
        "doc_id": "monuments_unesco_qutb_minar",
        "title": "UNESCO Advisory Body Evaluation: Qutb Minar and its Monuments",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/944.pdf",
        "filename": "unesco_qutb_minar_evaluation.pdf",
        "description": "13th-century red sandstone victory tower of Qutb Minar, Quwwat-ul-Islam mosque, and iron pillar of Delhi."
    },
    {
        "doc_id": "monuments_unesco_red_fort",
        "title": "UNESCO Advisory Body Evaluation: Red Fort Complex (Lal Qila)",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/1054.pdf",
        "filename": "unesco_red_fort_complex_evaluation.pdf",
        "description": "Shah Jahan's palatial red sandstone fortress in Delhi, Diwan-i-Aam, Diwan-i-Khas, and Mughal garden design."
    },
    {
        "doc_id": "monuments_unesco_humayun_tomb",
        "title": "UNESCO Advisory Body Evaluation: Humayun's Tomb, Delhi",
        "category": "monuments",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/633.pdf",
        "filename": "unesco_humayun_tomb_evaluation.pdf",
        "description": "First substantial garden-tomb on the Indian subcontinent, precursor to the Taj Mahal with Charbagh layout."
    },
    # ==========================================
    # CATEGORY: REGIONAL CULTURES
    # ==========================================
    {
        "doc_id": "regional_unesco_pattadakal_karnataka",
        "title": "UNESCO Advisory Body Evaluation: Monuments of Pattadakal (Karnataka Culture)",
        "category": "regional_culture",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/239.pdf",
        "filename": "unesco_pattadakal_karnataka_culture.pdf",
        "description": "Chalukya architectural synthesis in northern Karnataka, blending Nagara and Dravidian temple styles."
    },
    {
        "doc_id": "regional_unesco_rani_ki_vav_gujarat",
        "title": "UNESCO Advisory Body Evaluation: Rani-ki-Vav at Patan (Gujarat Culture)",
        "category": "regional_culture",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/922.pdf",
        "filename": "unesco_rani_ki_vav_gujarat_culture.pdf",
        "description": "11th-century Solanki subterranean stepwell architecture in Gujarat showcasing subterranean sculpture."
    },
    {
        "doc_id": "regional_unesco_churches_goa",
        "title": "UNESCO Advisory Body Evaluation: Churches and Convents of Goa",
        "category": "regional_culture",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/234.pdf",
        "filename": "unesco_churches_convents_goa_culture.pdf",
        "description": "Indo-Portuguese architecture, cultural traditions of Christian communities in Goa, and Manueline arts."
    },
    {
        "doc_id": "regional_unesco_elephanta_maharashtra",
        "title": "UNESCO Advisory Body Evaluation: Elephanta Caves (Maharashtra Culture)",
        "category": "regional_culture",
        "publisher": "UNESCO / ICOMOS World Heritage Centre",
        "url": "https://whc.unesco.org/archive/advisory_body_evaluation/244.pdf",
        "filename": "unesco_elephanta_caves_maharashtra.pdf",
        "description": "Rock art on Elephanta Island off Mumbai featuring the monumental Trimurti Sadashiva sculpture."
    },
    # ==========================================
    # CATEGORY: OTHER (SCIENCE, EDUCATION, SOCIETY)
    # ==========================================
    {
        "doc_id": "other_nios_science_tech_ancient",
        "title": "Science and Technology in Ancient India",
        "category": "other",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.15.pdf",
        "filename": "science_and_technology_ancient_india.pdf",
        "description": "Indian mathematics (Aryabhata, zero, decimal), astronomy, metallurgy, Ayurveda, and Charaka Samhita."
    },
    {
        "doc_id": "other_nios_science_tech_medieval",
        "title": "Science and Technology in Medieval & Modern India",
        "category": "other",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.16.pdf",
        "filename": "science_and_technology_medieval_modern_india.pdf",
        "description": "Astronomical observatories (Jantar Mantar), agriculture, glassmaking, and modern Indian scientific figures."
    },
    {
        "doc_id": "other_nios_education_in_india",
        "title": "Education in Ancient, Medieval and Modern India",
        "category": "other",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.17.pdf",
        "filename": "education_in_india_heritage.pdf",
        "description": "Gurukula system, ancient universities of Nalanda and Takshashila, pathashalas, and modern education."
    },
    {
        "doc_id": "other_nios_social_structure",
        "title": "Indian Social Structure - Values, Family and Community",
        "category": "other",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.18.pdf",
        "filename": "indian_social_structure_values.pdf",
        "description": "Varna and Ashrama systems, joint family values, purusharthas, and cultural ethos of Indian society."
    },
    {
        "doc_id": "other_nios_culture_and_environment",
        "title": "Culture and Environment: Indian Traditional Ecological Wisdom",
        "category": "other",
        "publisher": "National Institute of Open Schooling (Govt of India)",
        "url": "https://digital.nios.ac.in/content/223en/CH.21.pdf",
        "filename": "culture_and_environment_ecological_wisdom.pdf",
        "description": "Sacred groves, traditional rainwater harvesting (johad, bawari), reverence for rivers, and ecological ethics."
    },
]


class WebPDFCollector:
    """
    Autonomous cultural research agent for collecting, downloading, and indexing PDFs.
    """
    def __init__(
        self,
        documents_dir: Path = config.DOCUMENTS_DIR,
        manifest_path: Path = config.DOCUMENT_MANIFEST_PATH,
        report_path: Path = config.COLLECTION_REPORT_PATH,
    ):
        self.documents_dir = Path(documents_dir)
        self.manifest_path = Path(manifest_path)
        self.report_path = Path(report_path)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/pdf,application/xhtml+xml,text/html,*/*",
        }
        self.session = requests.Session()

    def download_single_document(
        self,
        doc_info: Dict[str, Any],
        max_retries: int = 2,
    ) -> Dict[str, Any]:
        """
        Downloads a single cultural PDF, validates magic bytes and page structure,
        and returns updated metadata record.
        """
        category = doc_info.get("category", "other")
        target_dir = self.documents_dir / category
        target_dir.mkdir(parents=True, exist_ok=True)

        filename = doc_info.get("filename", f"{doc_info['doc_id']}.pdf")
        target_path = target_dir / filename
        url = doc_info["url"]

        record = {
            "doc_id": doc_info["doc_id"],
            "title": doc_info["title"],
            "category": category,
            "publisher": doc_info.get("publisher", "Official Cultural Publication"),
            "url": url,
            "filename": filename,
            "local_path": str(target_path),
            "download_date": datetime.now().isoformat(),
            "file_size": 0,
            "sha256": "",
            "download_status": "PENDING",
            "validation_status": "UNVALIDATED",
            "processing_status": "UNPROCESSED",
            "error_message": "",
        }

        # Check if already downloaded and valid
        if target_path.exists():
            is_valid, _, meta = validate_pdf_file(target_path)
            if is_valid:
                record["download_status"] = "SUCCESS_CACHED"
                record["validation_status"] = "VALID"
                record["file_size"] = meta.get("file_size", 0)
                record["sha256"] = meta.get("sha256", "")
                return record

        # Perform download with retries
        for _ in range(max_retries):
            try:
                response = self.session.get(
                    url,
                    headers=self.headers,
                    verify=True,
                    stream=True,
                    timeout=25,
                )

                if response.status_code != 200:
                    record["download_status"] = "FAILED"
                    record["error_message"] = f"HTTP {response.status_code}"
                    time.sleep(1)
                    continue

                # Write to disk
                with open(target_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=32768):
                        if chunk:
                            f.write(chunk)

                # Validate downloaded file
                is_valid, val_msg, file_meta = validate_pdf_file(target_path)
                if is_valid:
                    record["download_status"] = "SUCCESS"
                    record["validation_status"] = "VALID"
                    record["file_size"] = file_meta.get("file_size", 0)
                    record["sha256"] = file_meta.get("sha256", "")
                    record["error_message"] = ""
                    return record
                else:
                    record["download_status"] = "FAILED"
                    record["validation_status"] = "INVALID"
                    record["error_message"] = val_msg
                    if target_path.exists():
                        target_path.unlink()  # Remove corrupted file

            except Exception as e:
                record["download_status"] = "ERROR"
                record["error_message"] = str(e)
                time.sleep(1)

        return record

    def run_collection(
        self,
        registry: List[Dict[str, Any]] = None,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Runs the full autonomous PDF collection workflow across all categories.
        """
        to_collect = registry or OFFICIAL_DOCUMENT_REGISTRY
        manifest_records = []
        category_counts = {}
        seen_hashes = {}
        duplicates_count = 0

        print(f"[WebCollector] Starting collection of {len(to_collect)} authentic Indian culture documents...")

        for idx, item in enumerate(to_collect, 1):
            print(f"[{idx}/{len(to_collect)}] Collecting: {item['title']} ({item['category']})...")
            record = self.download_single_document(item)

            # Check for duplicate hashes
            f_hash = record.get("sha256")
            if f_hash:
                if f_hash in seen_hashes:
                    duplicates_count += 1
                    record["is_duplicate"] = True
                    record["duplicate_of"] = seen_hashes[f_hash]
                else:
                    seen_hashes[f_hash] = record["filename"]
                    record["is_duplicate"] = False

            manifest_records.append(record)

            # Update category counts for successful downloads
            if record["download_status"] in ["SUCCESS", "SUCCESS_CACHED"]:
                cat = record["category"]
                category_counts[cat] = category_counts.get(cat, 0) + 1

        # Save document manifest
        self.save_manifest(manifest_records)

        # Generate collection report
        summary = self.generate_collection_report(manifest_records, category_counts, duplicates_count)

        return manifest_records, summary

    def save_manifest(self, manifest_records: List[Dict[str, Any]]):
        """Saves document manifest to data/metadata/document_manifest.json."""
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest_records, f, indent=2, ensure_ascii=False)
        print(f"[WebCollector] Manifest saved to {self.manifest_path}")

    def generate_collection_report(
        self,
        records: List[Dict[str, Any]],
        category_counts: Dict[str, int],
        duplicates: int,
    ) -> Dict[str, Any]:
        """
        Generates readable collection_report.md and returns summary dictionary.
        """
        total = len(records)
        successful = sum(1 for r in records if r["download_status"] in ["SUCCESS", "SUCCESS_CACHED"])
        failed = total - successful

        sources = set()
        for r in records:
            if r.get("publisher"):
                sources.add(r["publisher"])

        summary = {
            "total_documents": total,
            "successful_downloads": successful,
            "failed_downloads": failed,
            "duplicate_files": duplicates,
            "category_counts": category_counts,
            "source_publishers": list(sources),
            "generated_at": datetime.now().isoformat(),
        }

        # Build readable Markdown report
        md = f"""# IndianCulture AI - Online PDF Collection Report

**Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Target Knowledge Domain:** Authentic Indian Cultural Heritage & Diversity  
**Primary Authorities:** UNESCO, National Institute of Open Schooling (Govt of India), NCERT (Govt of India)

---

## 📊 Summary Statistics

| Metric | Value |
|---|---|
| **Total Cultural Documents Researched** | **{total}** |
| **Successfully Downloaded & Validated PDFs** | **{successful}** |
| **Failed Downloads** | **{failed}** |
| **Duplicate Files Detected** | **{duplicates}** |
| **Official Authorities / Publishers** | **{len(sources)}** |

---

## 🏛️ Category-Wise Document Distribution

| Category | Valid Documents | Status |
|---|---|---|
"""
        for cat in config.CATEGORIES:
            cnt = category_counts.get(cat, 0)
            status_emoji = "✅ Covered" if cnt > 0 else "⚠️ Need Additional"
            md += f"| **{cat.replace('_', ' ').title()}** | {cnt} | {status_emoji} |\n"

        md += f"""
---

## 🌐 Official Source Authorities

The knowledge base downloads verified primary publications directly from:
"""
        for src in sorted(sources):
            md += f"- **{src}**\n"

        md += f"""
---

## 📑 Detailed Collected Documents Manifest

| # | Document Title | Category | Publisher | File Size (KB) | Status |
|---|---|---|---|---|---|
"""
        for i, r in enumerate(records, 1):
            size_kb = round(r.get("file_size", 0) / 1024, 1)
            status_str = "✅ Valid" if r.get("validation_status") == "VALID" else f"❌ {r.get('download_status')}"
            md += f"| {i} | {r.get('title')} | `{r.get('category')}` | {r.get('publisher')} | {size_kb} KB | {status_str} |\n"

        md += """
---
*Report generated automatically by IndianCulture AI Autonomous Collector Agent.*
"""
        self.report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.report_path, "w", encoding="utf-8") as f:
            f.write(md)

        print(f"[WebCollector] Collection report saved to {self.report_path}")
        return summary

