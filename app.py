from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import sqlite3
import json
import os

app = Flask(__name__)
CORS(app)
DATABASE = 'telecom_ai.db'

# ==================== DATABASE SCHEMA ====================
SCHEMA = '''
CREATE TABLE IF NOT EXISTS domains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    code TEXT NOT NULL UNIQUE,
    description TEXT,
    color TEXT,
    etom_layer TEXT,
    icon TEXT
);
CREATE TABLE IF NOT EXISTS processes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain_id INTEGER,
    name TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'active',
    FOREIGN KEY (domain_id) REFERENCES domains(id)
);
CREATE TABLE IF NOT EXISTS macro_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    process_id INTEGER,
    name TEXT NOT NULL,
    description TEXT,
    order_num INTEGER DEFAULT 0,
    FOREIGN KEY (process_id) REFERENCES processes(id)
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    macro_step_id INTEGER,
    name TEXT NOT NULL,
    description TEXT,
    ai_classification TEXT DEFAULT 'human',
    order_num INTEGER DEFAULT 0,
    FOREIGN KEY (macro_step_id) REFERENCES macro_steps(id)
);
CREATE TABLE IF NOT EXISTS agent_families (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    color TEXT,
    icon TEXT
);
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT DEFAULT 'specialized',
    description TEXT,
    domain_id INTEGER,
    process_id INTEGER,
    family_id INTEGER,
    capabilities TEXT,
    FOREIGN KEY (domain_id) REFERENCES domains(id),
    FOREIGN KEY (process_id) REFERENCES processes(id),
    FOREIGN KEY (family_id) REFERENCES agent_families(id)
);
CREATE TABLE IF NOT EXISTS agent_connections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER,
    target_id INTEGER,
    connection_type TEXT DEFAULT 'appelle',
    FOREIGN KEY (source_id) REFERENCES agents(id),
    FOREIGN KEY (target_id) REFERENCES agents(id)
);
'''

# ==================== SEED DATA ====================
SEED = {
    'domains': [
        {'code': 'B2C', 'name': 'Grand Public', 'description': 'Services aux particuliers et grand public', 'color': '#3B82F6', 'etom_layer': 'Operations', 'icon': 'users'},
        {'code': 'B2B', 'name': 'Entreprises', 'description': 'Services aux entreprises et professionnels', 'color': '#8B5CF6', 'etom_layer': 'Operations', 'icon': 'briefcase'},
        {'code': 'NET', 'name': 'Réseau', 'description': 'Opérations et infrastructure réseau', 'color': '#10B981', 'etom_layer': 'Operations', 'icon': 'network'},
        {'code': 'IT',  'name': 'IT & Digital', 'description': 'Systèmes d\'information et transformation digitale', 'color': '#F59E0B', 'etom_layer': 'Enterprise', 'icon': 'cpu'},
        {'code': 'FIN', 'name': 'Finance', 'description': 'Gestion financière et comptabilité', 'color': '#EF4444', 'etom_layer': 'Enterprise', 'icon': 'trending-up'},
    ],
    'processes': [
        # B2C
        {'domain_code': 'B2C', 'name': 'Gestion du Churn B2C', 'description': 'Détection, prévention et rétention des clients grand public à risque de résiliation'},
        {'domain_code': 'B2C', 'name': 'Onboarding Client', 'description': 'Accueil et intégration des nouveaux clients particuliers'},
        {'domain_code': 'B2C', 'name': 'Gestion des Réclamations', 'description': 'Traitement et résolution des réclamations et litiges clients grand public'},
        {'domain_code': 'B2C', 'name': 'Fidélisation & Upsell', 'description': 'Détection des opportunités de fidélisation et montée en gamme des offres clients'},
        # B2B
        {'domain_code': 'B2B', 'name': 'Winback B2B', 'description': 'Reconquête des entreprises clientes ayant résilié leurs contrats'},
        {'domain_code': 'B2B', 'name': 'Gestion des Contrats Entreprise', 'description': 'Pilotage du cycle de vie des contrats B2B'},
        {'domain_code': 'B2B', 'name': 'Réponse aux Appels d\'Offres', 'description': 'Qualification, construction et soumission des réponses aux RFP/AO entreprises'},
        {'domain_code': 'B2B', 'name': 'Support Entreprise', 'description': 'Gestion des incidents et demandes de support pour les clients entreprises'},
        # Network
        {'domain_code': 'NET', 'name': 'Gestion des Incidents Réseau', 'description': 'Détection, diagnostic et résolution des incidents réseau'},
        {'domain_code': 'NET', 'name': 'Optimisation des Performances', 'description': 'Analyse et optimisation continue des performances réseau'},
        {'domain_code': 'NET', 'name': 'Planification de Capacité', 'description': 'Analyse de la demande et planification de l\'évolution des capacités réseau'},
        {'domain_code': 'NET', 'name': 'Sécurité & Cyberdéfense Réseau', 'description': 'Surveillance, détection et réponse aux menaces et attaques sur l\'infrastructure réseau'},
        # IT
        {'domain_code': 'IT',  'name': 'DevSecOps', 'description': 'Intégration de la sécurité dans le cycle de développement et déploiement continu'},
        {'domain_code': 'IT',  'name': 'Gestion ITSM', 'description': 'Gestion des services IT selon le référentiel ITIL'},
        {'domain_code': 'IT',  'name': 'Gestion des Données & BI', 'description': 'Gouvernance, qualité et valorisation des données d\'entreprise'},
        {'domain_code': 'IT',  'name': 'Cybersécurité IT', 'description': 'Détection des menaces, réponse aux incidents et durcissement de la sécurité informatique'},
        # Finance
        {'domain_code': 'FIN', 'name': 'Comptes Fournisseurs', 'description': 'Traitement des factures fournisseurs et gestion des paiements (Account Payable)'},
        {'domain_code': 'FIN', 'name': 'Revenue Assurance', 'description': 'Détection des fuites de revenus et réconciliation des flux financiers'},
        {'domain_code': 'FIN', 'name': 'Comptes Clients (AR)', 'description': 'Facturation, recouvrement et gestion des créances clients'},
        {'domain_code': 'FIN', 'name': 'Contrôle de Gestion', 'description': 'Budget, prévisions, reporting de gestion et analyse des écarts'},
    ],
    'macro_steps': {
        'Gestion du Churn B2C': [
            {'name': 'Détection & Scoring', 'description': 'Collecte des données et calcul des scores de risque de churn', 'order': 1},
            {'name': 'Stratégie de Rétention', 'description': 'Définition des offres et canaux de communication adaptés', 'order': 2},
            {'name': 'Engagement Client', 'description': 'Prise de contact et présentation des offres de rétention', 'order': 3},
            {'name': 'Exécution & Suivi', 'description': 'Mise en oeuvre des actions de rétention et suivi', 'order': 4},
            {'name': 'Pilotage & Optimisation', 'description': 'Analyse des résultats et amélioration continue', 'order': 5},
        ],
        'Winback B2B': [
            {'name': 'Identification des Clients Perdus', 'description': 'Analyse du portefeuille résilié et scoring du potentiel de reconquête', 'order': 1},
            {'name': 'Segmentation & Priorisation', 'description': 'Classement des comptes par potentiel de revenu et faisabilité', 'order': 2},
            {'name': 'Approche Personnalisée', 'description': 'Construction d\'offres sur mesure et plan de contact', 'order': 3},
            {'name': 'Négociation & Proposition', 'description': 'Conduite de la négociation commerciale et contractuelle', 'order': 4},
            {'name': 'Réactivation des Services', 'description': 'Migration technique, activation et suivi post-réactivation', 'order': 5},
        ],
        'DevSecOps': [
            {'name': 'Planification & Exigences', 'description': 'Définition des user stories et des exigences de sécurité', 'order': 1},
            {'name': 'Développement Sécurisé', 'description': 'Écriture du code, revue et analyse de sécurité statique', 'order': 2},
            {'name': 'Tests Automatisés', 'description': 'Tests unitaires, d\'intégration et de sécurité dynamiques', 'order': 3},
            {'name': 'Déploiement Continu', 'description': 'Pipeline CI/CD, infrastructure as code et gestion des releases', 'order': 4},
            {'name': 'Opérations & Monitoring', 'description': 'Surveillance applicative, réponse aux incidents et gestion des vulnérabilités', 'order': 5},
        ],
        'Comptes Fournisseurs': [
            {'name': 'Réception des Factures', 'description': 'Capture, numérisation et extraction des données de facturation', 'order': 1},
            {'name': 'Validation & Rapprochement', 'description': 'Contrôle des montants, rapprochement PO et résolution des litiges', 'order': 2},
            {'name': 'Autorisation de Paiement', 'description': 'Circuit d\'approbation multi-niveaux et vérification budgétaire', 'order': 3},
            {'name': 'Traitement du Paiement', 'description': 'Exécution des virements et réconciliation bancaire', 'order': 4},
            {'name': 'Reporting & Analyse', 'description': 'Reporting de trésorerie, analyse fournisseurs et piste d\'audit', 'order': 5},
        ],
        'Onboarding Client': [
            {'name': 'Souscription & Vérification', 'description': 'Collecte et validation des informations client', 'order': 1},
            {'name': 'Activation des Services', 'description': 'Provisioning technique et configuration des services', 'order': 2},
            {'name': 'Accueil & Formation', 'description': 'Communication de bienvenue et guidage client', 'order': 3},
        ],
        'Gestion des Réclamations': [
            {'name': 'Réception & Qualification Réclamation', 'description': 'Capture et triage des réclamations clients', 'order': 1},
            {'name': 'Traitement & Résolution Réclamation', 'description': 'Analyse et résolution des réclamations', 'order': 2},
            {'name': 'Suivi & Satisfaction Réclamation', 'description': 'Mesure de la satisfaction et amélioration continue', 'order': 3},
        ],
        'Fidélisation & Upsell': [
            {'name': 'Identification Opportunités Upsell', 'description': 'Scoring des opportunités de montée en gamme', 'order': 1},
            {'name': 'Proposition Fidélisation', 'description': 'Génération et présentation des offres de fidélisation', 'order': 2},
            {'name': 'Conversion & Suivi Fidélisation', 'description': 'Mise en oeuvre et suivi des conversions', 'order': 3},
        ],
        'Réponse aux Appels d\'Offres': [
            {'name': 'Réception & Analyse RFP', 'description': 'Qualification et analyse des appels d\'offres reçus', 'order': 1},
            {'name': 'Construction de l\'Offre AO', 'description': 'Élaboration de la réponse technique et commerciale', 'order': 2},
            {'name': 'Soumission & Soutenance AO', 'description': 'Dépôt de l\'offre et soutenance devant le client', 'order': 3},
            {'name': 'Attribution & Contractualisation AO', 'description': 'Négociation finale et signature du contrat', 'order': 4},
        ],
        'Support Entreprise': [
            {'name': 'Prise en Charge Support B2B', 'description': 'Réception, qualification et assignation du ticket', 'order': 1},
            {'name': 'Diagnostic & Résolution Support B2B', 'description': 'Analyse et résolution de l\'incident', 'order': 2},
            {'name': 'Escalade & Clôture Support B2B', 'description': 'Suivi client et clôture du dossier', 'order': 3},
        ],
        'Planification de Capacité': [
            {'name': 'Analyse de la Demande Réseau', 'description': 'Collecte et prévision des besoins en capacité', 'order': 1},
            {'name': 'Dimensionnement Réseau', 'description': 'Modélisation et recommandations de dimensionnement', 'order': 2},
            {'name': 'Validation Budget & Déploiement', 'description': 'Validation budgétaire et suivi du déploiement', 'order': 3},
        ],
        'Sécurité & Cyberdéfense Réseau': [
            {'name': 'Surveillance & Détection Menaces', 'description': 'Monitoring et détection des menaces réseau', 'order': 1},
            {'name': 'Analyse & Qualification des Menaces', 'description': 'Investigation et qualification des incidents de sécurité réseau', 'order': 2},
            {'name': 'Réponse & Remédiation Réseau', 'description': 'Containment, remédiation et renforcement post-incident', 'order': 3},
        ],
        'Gestion des Données & BI': [
            {'name': 'Collecte & Intégration Données', 'description': 'Ingestion et transformation des données multi-sources', 'order': 1},
            {'name': 'Qualité & Gouvernance Données', 'description': 'Contrôle qualité et gouvernance des données', 'order': 2},
            {'name': 'Valorisation & Analytics', 'description': 'Analytics, BI et génération d\'insights', 'order': 3},
        ],
        'Cybersécurité IT': [
            {'name': 'Surveillance & Détection IT', 'description': 'Monitoring SOC et détection des menaces informatiques', 'order': 1},
            {'name': 'Analyse & Qualification IT', 'description': 'Investigation et qualification des incidents IT', 'order': 2},
            {'name': 'Réponse & Prévention IT', 'description': 'Réponse aux incidents et durcissement de la sécurité', 'order': 3},
        ],
        'Comptes Clients (AR)': [
            {'name': 'Facturation Client', 'description': 'Génération et envoi des factures clients', 'order': 1},
            {'name': 'Recouvrement', 'description': 'Relances et gestion des impayés', 'order': 2},
            {'name': 'Litiges & Contentieux AR', 'description': 'Traitement des litiges et transmission au contentieux', 'order': 3},
        ],
        'Contrôle de Gestion': [
            {'name': 'Budget & Prévisions', 'description': 'Construction budgétaire et prévisions financières', 'order': 1},
            {'name': 'Reporting de Gestion', 'description': 'Tableaux de bord et reporting de performance', 'order': 2},
            {'name': 'Analyse des Écarts', 'description': 'Analyse budget/réel et recommandations correctives', 'order': 3},
        ],
        'Gestion des Incidents Réseau': [
            {'name': 'Détection & Alerte', 'description': 'Surveillance du réseau et déclenchement des alertes', 'order': 1},
            {'name': 'Diagnostic & Triage', 'description': 'Analyse de la cause racine et classification de l\'incident', 'order': 2},
            {'name': 'Résolution', 'description': 'Mise en oeuvre des actions correctives', 'order': 3},
            {'name': 'Retour d\'Expérience', 'description': 'Documentation et amélioration des procédures', 'order': 4},
        ],
        'Gestion des Contrats Entreprise': [
            {'name': 'Qualification & Proposition', 'description': 'Analyse des besoins et création de l\'offre', 'order': 1},
            {'name': 'Négociation & Signature', 'description': 'Conduite de la négociation et finalisation du contrat', 'order': 2},
            {'name': 'Exécution & Suivi', 'description': 'Pilotage des engagements contractuels et SLAs', 'order': 3},
            {'name': 'Renouvellement', 'description': 'Anticipation et gestion des renouvellements', 'order': 4},
        ],
        'Optimisation des Performances': [
            {'name': 'Collecte de Métriques', 'description': 'Agrégation des indicateurs de performance réseau', 'order': 1},
            {'name': 'Analyse & Détection d\'Anomalies', 'description': 'Identification des goulets d\'étranglement et anomalies', 'order': 2},
            {'name': 'Plan d\'Actions', 'description': 'Définition et priorisation des optimisations', 'order': 3},
        ],
        'Gestion ITSM': [
            {'name': 'Gestion des Demandes', 'description': 'Réception et traitement des demandes utilisateurs', 'order': 1},
            {'name': 'Gestion des Incidents IT', 'description': 'Résolution des incidents de service IT', 'order': 2},
            {'name': 'Gestion des Changements', 'description': 'Pilotage du processus de changement', 'order': 3},
        ],
        'Revenue Assurance': [
            {'name': 'Collecte & Réconciliation', 'description': 'Agrégation des données de facturation et usage', 'order': 1},
            {'name': 'Détection des Fuites', 'description': 'Identification des écarts et anomalies de revenus', 'order': 2},
            {'name': 'Investigation & Correction', 'description': 'Analyse des causes et mise en place des correctifs', 'order': 3},
        ],
    },
    'activities': {
        # B2C CHURN
        'Détection & Scoring': [
            {'name': 'Collecte des données clients (CRM, usage, réseau)', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse des comportements d\'usage et patterns', 'ai': 'agentic', 'order': 2},
            {'name': 'Calcul du score de propension au churn (ML)', 'ai': 'agentic', 'order': 3},
            {'name': 'Identification et segmentation des clients à risque', 'ai': 'agentic', 'order': 4},
            {'name': 'Génération du rapport de détection hebdomadaire', 'ai': 'genai', 'order': 5},
        ],
        'Stratégie de Rétention': [
            {'name': 'Segmentation fine des clients à risque', 'ai': 'agentic', 'order': 1},
            {'name': 'Génération d\'offres personnalisées par segment', 'ai': 'genai', 'order': 2},
            {'name': 'Sélection du canal de communication optimal', 'ai': 'agentic', 'order': 3},
            {'name': 'Validation de la stratégie par le responsable', 'ai': 'human', 'order': 4},
            {'name': 'Planification des campagnes de contact', 'ai': 'agentic', 'order': 5},
        ],
        'Engagement Client': [
            {'name': 'Déclenchement de la campagne d\'outreach', 'ai': 'agentic', 'order': 1},
            {'name': 'Interaction via chatbot conversationnel', 'ai': 'genai', 'order': 2},
            {'name': 'Présentation de l\'offre de rétention', 'ai': 'genai', 'order': 3},
            {'name': 'Transfert vers conseiller humain si nécessaire', 'ai': 'human', 'order': 4},
            {'name': 'Gestion des objections complexes', 'ai': 'human', 'order': 5},
        ],
        'Exécution & Suivi': [
            {'name': 'Enregistrement de l\'acceptation de l\'offre', 'ai': 'agentic', 'order': 1},
            {'name': 'Renouvellement et mise à jour du contrat', 'ai': 'agentic', 'order': 2},
            {'name': 'Suivi de satisfaction post-rétention', 'ai': 'genai', 'order': 3},
            {'name': 'Clôture et archivage du dossier', 'ai': 'agentic', 'order': 4},
        ],
        'Pilotage & Optimisation': [
            {'name': 'Suivi des KPIs de rétention en temps réel', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse de l\'efficacité des campagnes', 'ai': 'agentic', 'order': 2},
            {'name': 'Décision de réentraînement des modèles ML', 'ai': 'human', 'order': 3},
            {'name': 'Génération du reporting exécutif mensuel', 'ai': 'genai', 'order': 4},
        ],
        # B2B WINBACK
        'Identification des Clients Perdus': [
            {'name': 'Extraction des comptes résiliés du CRM', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse des raisons de résiliation par catégorie', 'ai': 'agentic', 'order': 2},
            {'name': 'Scoring du potentiel de reconquête (revenu, faisabilité)', 'ai': 'agentic', 'order': 3},
            {'name': 'Analyse des mouvements de la concurrence', 'ai': 'genai', 'order': 4},
        ],
        'Segmentation & Priorisation': [
            {'name': 'Classement des comptes par score de priorité', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse du contexte concurrentiel par compte', 'ai': 'genai', 'order': 2},
            {'name': 'Validation de la liste cible par le management', 'ai': 'human', 'order': 3},
            {'name': 'Assignation des comptes aux account managers', 'ai': 'agentic', 'order': 4},
        ],
        'Approche Personnalisée': [
            {'name': 'Recherche et synthèse du contexte client', 'ai': 'genai', 'order': 1},
            {'name': 'Création d\'offre commerciale sur mesure', 'ai': 'genai', 'order': 2},
            {'name': 'Orchestration de la communication multi-canal', 'ai': 'agentic', 'order': 3},
            {'name': 'Premier contact par l\'account manager', 'ai': 'human', 'order': 4},
        ],
        'Négociation & Proposition': [
            {'name': 'Conception de la solution technique adaptée', 'ai': 'human', 'order': 1},
            {'name': 'Conduite de la négociation commerciale', 'ai': 'human', 'order': 2},
            {'name': 'Rédaction automatisée du contrat', 'ai': 'genai', 'order': 3},
            {'name': 'Validation juridique du contrat', 'ai': 'human', 'order': 4},
        ],
        'Réactivation des Services': [
            {'name': 'Planification et coordination de la migration technique', 'ai': 'agentic', 'order': 1},
            {'name': 'Provisioning et activation des services', 'ai': 'agentic', 'order': 2},
            {'name': 'Configuration et paramétrage des accès', 'ai': 'agentic', 'order': 3},
            {'name': 'Suivi de la satisfaction post-réactivation', 'ai': 'agentic', 'order': 4},
            {'name': 'Génération du bilan de réactivation', 'ai': 'genai', 'order': 5},
        ],
        # DEVSECOPS
        'Planification & Exigences': [
            {'name': 'Génération de user stories à partir des specs', 'ai': 'genai', 'order': 1},
            {'name': 'Définition des exigences de sécurité (threat modeling)', 'ai': 'human', 'order': 2},
            {'name': 'Vérification automatisée de la conformité réglementaire', 'ai': 'agentic', 'order': 3},
            {'name': 'Estimation et planification du sprint', 'ai': 'genai', 'order': 4},
        ],
        'Développement Sécurisé': [
            {'name': 'Assistance à la génération de code (Copilot)', 'ai': 'genai', 'order': 1},
            {'name': 'Revue de code automatisée (qualité et sécurité)', 'ai': 'agentic', 'order': 2},
            {'name': 'Scan de sécurité statique (SAST)', 'ai': 'agentic', 'order': 3},
            {'name': 'Analyse des dépendances et vulnérabilités (SCA)', 'ai': 'agentic', 'order': 4},
            {'name': 'Validation et merge par le développeur senior', 'ai': 'human', 'order': 5},
        ],
        'Tests Automatisés': [
            {'name': 'Génération et exécution des tests unitaires', 'ai': 'agentic', 'order': 1},
            {'name': 'Tests d\'intégration automatisés', 'ai': 'agentic', 'order': 2},
            {'name': 'Tests de sécurité dynamiques (DAST)', 'ai': 'agentic', 'order': 3},
            {'name': 'Tests de performance et de charge', 'ai': 'agentic', 'order': 4},
            {'name': 'Validation humaine des cas de test critiques', 'ai': 'human', 'order': 5},
        ],
        'Déploiement Continu': [
            {'name': 'Exécution du pipeline CI/CD automatisé', 'ai': 'agentic', 'order': 1},
            {'name': 'Provisioning d\'infrastructure (IaC - Terraform)', 'ai': 'agentic', 'order': 2},
            {'name': 'Approbation du déploiement en production', 'ai': 'human', 'order': 3},
            {'name': 'Rollback automatique en cas d\'anomalie', 'ai': 'agentic', 'order': 4},
        ],
        'Opérations & Monitoring': [
            {'name': 'Monitoring applicatif et détection d\'anomalies', 'ai': 'agentic', 'order': 1},
            {'name': 'Réponse automatisée aux incidents de sécurité', 'ai': 'agentic', 'order': 2},
            {'name': 'Gestion et priorisation des vulnérabilités', 'ai': 'agentic', 'order': 3},
            {'name': 'Décision d\'escalade et gestion de crise', 'ai': 'human', 'order': 4},
            {'name': 'Génération du rapport de conformité (DORA/SOC2)', 'ai': 'genai', 'order': 5},
        ],
        # COMPTES FOURNISSEURS
        'Réception des Factures': [
            {'name': 'Capture multi-canal des factures (email, EDI, portail)', 'ai': 'agentic', 'order': 1},
            {'name': 'Numérisation et OCR des documents papier', 'ai': 'agentic', 'order': 2},
            {'name': 'Extraction intelligente des données (LLM)', 'ai': 'genai', 'order': 3},
            {'name': 'Validation du format et des données obligatoires', 'ai': 'agentic', 'order': 4},
        ],
        'Validation & Rapprochement': [
            {'name': 'Rapprochement automatique avec les bons de commande', 'ai': 'agentic', 'order': 1},
            {'name': 'Vérification des montants et des conditions', 'ai': 'agentic', 'order': 2},
            {'name': 'Routage automatique pour approbation', 'ai': 'agentic', 'order': 3},
            {'name': 'Résolution des litiges et anomalies', 'ai': 'human', 'order': 4},
        ],
        'Autorisation de Paiement': [
            {'name': 'Vérification de la disponibilité budgétaire', 'ai': 'agentic', 'order': 1},
            {'name': 'Circuit d\'approbation multi-niveaux', 'ai': 'human', 'order': 2},
            {'name': 'Planification optimisée des paiements', 'ai': 'agentic', 'order': 3},
        ],
        'Traitement du Paiement': [
            {'name': 'Exécution automatisée des virements bancaires', 'ai': 'agentic', 'order': 1},
            {'name': 'Confirmation et notification au fournisseur', 'ai': 'agentic', 'order': 2},
            {'name': 'Réconciliation bancaire automatisée', 'ai': 'agentic', 'order': 3},
        ],
        'Reporting & Analyse': [
            {'name': 'Génération du reporting de trésorerie (DPO, aging)', 'ai': 'genai', 'order': 1},
            {'name': 'Analyse comportementale des fournisseurs', 'ai': 'agentic', 'order': 2},
            {'name': 'Piste d\'audit et archivage réglementaire', 'ai': 'agentic', 'order': 3},
            {'name': 'Prévisions de besoins de liquidités', 'ai': 'agentic', 'order': 4},
        ],
        # OTHER PROCESSES (simplified)
        'Souscription & Vérification': [
            {'name': 'Collecte des informations via formulaire intelligent', 'ai': 'genai', 'order': 1},
            {'name': 'Vérification KYC et scoring crédit', 'ai': 'agentic', 'order': 2},
            {'name': 'Validation manuelle des cas complexes', 'ai': 'human', 'order': 3},
        ],
        'Activation des Services': [
            {'name': 'Provisioning technique automatisé', 'ai': 'agentic', 'order': 1},
            {'name': 'Test et validation des services activés', 'ai': 'agentic', 'order': 2},
        ],
        'Accueil & Formation': [
            {'name': 'Envoi du kit de bienvenue personnalisé', 'ai': 'genai', 'order': 1},
            {'name': 'Assistant onboarding conversationnel', 'ai': 'genai', 'order': 2},
            {'name': 'Suivi de l\'adoption et des premières interactions', 'ai': 'agentic', 'order': 3},
        ],
        'Détection & Alerte': [
            {'name': 'Surveillance temps réel des équipements réseau', 'ai': 'agentic', 'order': 1},
            {'name': 'Corrélation d\'alertes et déduplication', 'ai': 'agentic', 'order': 2},
            {'name': 'Notification automatique des équipes NOC', 'ai': 'agentic', 'order': 3},
        ],
        'Diagnostic & Triage': [
            {'name': 'Analyse automatique de la cause racine (RCA)', 'ai': 'agentic', 'order': 1},
            {'name': 'Classification et priorisation de l\'incident', 'ai': 'agentic', 'order': 2},
            {'name': 'Escalade vers l\'expert humain si nécessaire', 'ai': 'human', 'order': 3},
        ],
        'Résolution': [
            {'name': 'Suggestion des actions correctives (knowledge base)', 'ai': 'genai', 'order': 1},
            {'name': 'Application automatique des remèdes standard', 'ai': 'agentic', 'order': 2},
            {'name': 'Intervention terrain par les techniciens', 'ai': 'human', 'order': 3},
        ],
        'Retour d\'Expérience': [
            {'name': 'Génération automatique du post-mortem', 'ai': 'genai', 'order': 1},
            {'name': 'Mise à jour de la base de connaissance', 'ai': 'agentic', 'order': 2},
        ],
        'Qualification & Proposition': [
            {'name': 'Analyse des besoins et contexte client', 'ai': 'genai', 'order': 1},
            {'name': 'Construction de l\'offre commerciale', 'ai': 'human', 'order': 2},
            {'name': 'Génération automatique du dossier de proposition', 'ai': 'genai', 'order': 3},
        ],
        'Négociation & Signature': [
            {'name': 'Conduite de la négociation commerciale', 'ai': 'human', 'order': 1},
            {'name': 'Génération du contrat final', 'ai': 'genai', 'order': 2},
            {'name': 'Signature électronique et archivage', 'ai': 'agentic', 'order': 3},
        ],
        'Exécution & Suivi': [
            {'name': 'Suivi automatisé des engagements SLA', 'ai': 'agentic', 'order': 1},
            {'name': 'Alertes de dépassement et escalade', 'ai': 'agentic', 'order': 2},
            {'name': 'Reporting client mensuel', 'ai': 'genai', 'order': 3},
        ],
        'Renouvellement': [
            {'name': 'Détection anticipée des échéances contractuelles', 'ai': 'agentic', 'order': 1},
            {'name': 'Génération d\'une proposition de renouvellement', 'ai': 'genai', 'order': 2},
            {'name': 'Négociation et signature du renouvellement', 'ai': 'human', 'order': 3},
        ],
        'Collecte de Métriques': [
            {'name': 'Agrégation des métriques réseau multi-sources', 'ai': 'agentic', 'order': 1},
            {'name': 'Normalisation et stockage dans le data lake', 'ai': 'agentic', 'order': 2},
        ],
        'Analyse & Détection d\'Anomalies': [
            {'name': 'Détection d\'anomalies par ML (autoencoders)', 'ai': 'agentic', 'order': 1},
            {'name': 'Identification des goulets d\'étranglement', 'ai': 'agentic', 'order': 2},
            {'name': 'Génération du rapport d\'analyse', 'ai': 'genai', 'order': 3},
        ],
        'Plan d\'Actions': [
            {'name': 'Recommandation automatique d\'optimisations', 'ai': 'agentic', 'order': 1},
            {'name': 'Validation et priorisation humaine', 'ai': 'human', 'order': 2},
        ],
        'Gestion des Demandes': [
            {'name': 'Classification et routage automatique des tickets', 'ai': 'agentic', 'order': 1},
            {'name': 'Résolution automatique des demandes standard', 'ai': 'genai', 'order': 2},
            {'name': 'Escalade vers technicien pour cas complexes', 'ai': 'human', 'order': 3},
        ],
        'Gestion des Incidents IT': [
            {'name': 'Détection et corrélation des incidents IT', 'ai': 'agentic', 'order': 1},
            {'name': 'Diagnostic automatisé et suggestion de remède', 'ai': 'genai', 'order': 2},
            {'name': 'Résolution manuelle des incidents critiques', 'ai': 'human', 'order': 3},
        ],
        'Gestion des Changements': [
            {'name': 'Analyse d\'impact du changement', 'ai': 'agentic', 'order': 1},
            {'name': 'Approbation par le CAB (Change Advisory Board)', 'ai': 'human', 'order': 2},
            {'name': 'Déploiement et validation post-changement', 'ai': 'agentic', 'order': 3},
        ],
        'Collecte & Réconciliation': [
            {'name': 'Agrégation des données de facturation et d\'usage', 'ai': 'agentic', 'order': 1},
            {'name': 'Réconciliation automatique des flux', 'ai': 'agentic', 'order': 2},
        ],
        'Détection des Fuites': [
            {'name': 'Détection statistique des anomalies de revenus', 'ai': 'agentic', 'order': 1},
            {'name': 'Génération d\'alertes et qualification', 'ai': 'agentic', 'order': 2},
        ],
        'Investigation & Correction': [
            {'name': 'Investigation et analyse de cause racine', 'ai': 'human', 'order': 1},
            {'name': 'Mise en place des correctifs techniques', 'ai': 'agentic', 'order': 2},
            {'name': 'Rapport d\'audit et recouvrement', 'ai': 'genai', 'order': 3},
        ],
        # GESTION DES RÉCLAMATIONS
        'Réception & Qualification Réclamation': [
            {'name': 'Capture de la réclamation (tous canaux)', 'ai': 'agentic', 'order': 1},
            {'name': 'Classification et scoring de la criticité', 'ai': 'agentic', 'order': 2},
            {'name': 'Routage automatique vers l\'équipe compétente', 'ai': 'agentic', 'order': 3},
            {'name': 'Accusé de réception personnalisé au client', 'ai': 'genai', 'order': 4},
        ],
        'Traitement & Résolution Réclamation': [
            {'name': 'Analyse du contexte client et historique', 'ai': 'agentic', 'order': 1},
            {'name': 'Diagnostic et identification de la cause', 'ai': 'agentic', 'order': 2},
            {'name': 'Résolution automatique des cas standards', 'ai': 'agentic', 'order': 3},
            {'name': 'Traitement humain des cas complexes', 'ai': 'human', 'order': 4},
            {'name': 'Rédaction de la réponse au client', 'ai': 'genai', 'order': 5},
        ],
        'Suivi & Satisfaction Réclamation': [
            {'name': 'Enquête de satisfaction post-résolution (NPS)', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse des tendances et récidives', 'ai': 'agentic', 'order': 2},
            {'name': 'Rapport hebdomadaire qualité de service', 'ai': 'genai', 'order': 3},
        ],
        # FIDÉLISATION & UPSELL
        'Identification Opportunités Upsell': [
            {'name': 'Scoring de propension à l\'upsell/cross-sell', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse des usages et signaux d\'intérêt', 'ai': 'agentic', 'order': 2},
            {'name': 'Sélection des offres adaptées par segment', 'ai': 'agentic', 'order': 3},
        ],
        'Proposition Fidélisation': [
            {'name': 'Génération d\'offres personnalisées (LLM)', 'ai': 'genai', 'order': 1},
            {'name': 'Campagne de communication ciblée', 'ai': 'agentic', 'order': 2},
            {'name': 'Présentation de l\'offre par chatbot ou conseiller', 'ai': 'genai', 'order': 3},
            {'name': 'Validation par le responsable commercial', 'ai': 'human', 'order': 4},
        ],
        'Conversion & Suivi Fidélisation': [
            {'name': 'Mise à jour automatique du contrat et facturation', 'ai': 'agentic', 'order': 1},
            {'name': 'Suivi de l\'adoption des nouvelles offres', 'ai': 'agentic', 'order': 2},
            {'name': 'Reporting mensuel de l\'upsell', 'ai': 'genai', 'order': 3},
        ],
        # APPELS D'OFFRES B2B
        'Réception & Analyse RFP': [
            {'name': 'Réception et parsing automatique du cahier des charges', 'ai': 'agentic', 'order': 1},
            {'name': 'Qualification de l\'opportunité (go/no-go)', 'ai': 'human', 'order': 2},
            {'name': 'Synthèse des exigences clés par LLM', 'ai': 'genai', 'order': 3},
            {'name': 'Vérification de conformité réglementaire', 'ai': 'agentic', 'order': 4},
        ],
        'Construction de l\'Offre AO': [
            {'name': 'Recherche et sélection des solutions techniques', 'ai': 'human', 'order': 1},
            {'name': 'Génération du mémoire technique (LLM)', 'ai': 'genai', 'order': 2},
            {'name': 'Calcul automatique du pricing et marge', 'ai': 'agentic', 'order': 3},
            {'name': 'Revue et validation de l\'offre finale', 'ai': 'human', 'order': 4},
        ],
        'Soumission & Soutenance AO': [
            {'name': 'Montage et envoi du dossier de réponse', 'ai': 'agentic', 'order': 1},
            {'name': 'Préparation des supports de soutenance', 'ai': 'genai', 'order': 2},
            {'name': 'Soutenance et questions-réponses', 'ai': 'human', 'order': 3},
        ],
        'Attribution & Contractualisation AO': [
            {'name': 'Analyse du retour de la commission', 'ai': 'agentic', 'order': 1},
            {'name': 'Négociation des conditions finales', 'ai': 'human', 'order': 2},
            {'name': 'Génération et signature du contrat', 'ai': 'genai', 'order': 3},
        ],
        # SUPPORT ENTREPRISE
        'Prise en Charge Support B2B': [
            {'name': 'Réception et classification du ticket', 'ai': 'agentic', 'order': 1},
            {'name': 'Vérification du niveau de service (SLA)', 'ai': 'agentic', 'order': 2},
            {'name': 'Assignation au bon expert (L1/L2/L3)', 'ai': 'agentic', 'order': 3},
        ],
        'Diagnostic & Résolution Support B2B': [
            {'name': 'Diagnostic automatisé depuis la base de connaissance', 'ai': 'genai', 'order': 1},
            {'name': 'Résolution des incidents standards', 'ai': 'agentic', 'order': 2},
            {'name': 'Escalade et coordination des experts', 'ai': 'human', 'order': 3},
        ],
        'Escalade & Clôture Support B2B': [
            {'name': 'Notification proactive du client sur l\'avancement', 'ai': 'agentic', 'order': 1},
            {'name': 'Rapport de résolution et mesures préventives', 'ai': 'genai', 'order': 2},
            {'name': 'Enquête de satisfaction B2B', 'ai': 'agentic', 'order': 3},
        ],
        # PLANIFICATION CAPACITÉ RÉSEAU
        'Analyse de la Demande Réseau': [
            {'name': 'Collecte des données de trafic et usages', 'ai': 'agentic', 'order': 1},
            {'name': 'Prévision de la demande à 12/24 mois (ML)', 'ai': 'agentic', 'order': 2},
            {'name': 'Identification des zones de saturation', 'ai': 'agentic', 'order': 3},
        ],
        'Dimensionnement Réseau': [
            {'name': 'Modélisation des scénarios d\'évolution', 'ai': 'agentic', 'order': 1},
            {'name': 'Recommandation du plan de dimensionnement', 'ai': 'genai', 'order': 2},
            {'name': 'Validation par les experts réseau', 'ai': 'human', 'order': 3},
        ],
        'Validation Budget & Déploiement': [
            {'name': 'Estimation des coûts d\'investissement (CAPEX)', 'ai': 'agentic', 'order': 1},
            {'name': 'Arbitrage et validation par le COMEX', 'ai': 'human', 'order': 2},
            {'name': 'Suivi de l\'exécution du plan de déploiement', 'ai': 'agentic', 'order': 3},
        ],
        # SÉCURITÉ RÉSEAU
        'Surveillance & Détection Menaces': [
            {'name': 'Monitoring temps réel du trafic réseau (SIEM)', 'ai': 'agentic', 'order': 1},
            {'name': 'Détection d\'anomalies comportementales (ML)', 'ai': 'agentic', 'order': 2},
            {'name': 'Corrélation des événements de sécurité', 'ai': 'agentic', 'order': 3},
        ],
        'Analyse & Qualification des Menaces': [
            {'name': 'Analyse et qualification des alertes (SOC)', 'ai': 'agentic', 'order': 1},
            {'name': 'Threat intelligence et enrichissement contexte', 'ai': 'genai', 'order': 2},
            {'name': 'Évaluation de l\'impact potentiel', 'ai': 'human', 'order': 3},
        ],
        'Réponse & Remédiation Réseau': [
            {'name': 'Isolation et confinement automatiques', 'ai': 'agentic', 'order': 1},
            {'name': 'Coordination de la réponse (CSIRT)', 'ai': 'human', 'order': 2},
            {'name': 'Remédiation et durcissement post-incident', 'ai': 'agentic', 'order': 3},
            {'name': 'Rapport de sécurité et retour d\'expérience', 'ai': 'genai', 'order': 4},
        ],
        # GESTION DES DONNÉES & BI
        'Collecte & Intégration Données': [
            {'name': 'Ingestion multi-sources (BSS, OSS, CRM, Réseau)', 'ai': 'agentic', 'order': 1},
            {'name': 'Transformation et normalisation (ETL/ELT)', 'ai': 'agentic', 'order': 2},
            {'name': 'Alimentation du Data Lakehouse', 'ai': 'agentic', 'order': 3},
        ],
        'Qualité & Gouvernance Données': [
            {'name': 'Contrôle qualité et profilage des données', 'ai': 'agentic', 'order': 1},
            {'name': 'Détection et correction des anomalies', 'ai': 'agentic', 'order': 2},
            {'name': 'Gestion du catalogue de données (RGPD)', 'ai': 'human', 'order': 3},
        ],
        'Valorisation & Analytics': [
            {'name': 'Construction des modèles analytiques et ML', 'ai': 'agentic', 'order': 1},
            {'name': 'Génération automatique de dashboards BI', 'ai': 'genai', 'order': 2},
            {'name': 'Insights narratifs et recommandations (LLM)', 'ai': 'genai', 'order': 3},
        ],
        # CYBERSÉCURITÉ IT
        'Surveillance & Détection IT': [
            {'name': 'Monitoring EDR/XDR des endpoints', 'ai': 'agentic', 'order': 1},
            {'name': 'Analyse comportementale des utilisateurs (UEBA)', 'ai': 'agentic', 'order': 2},
            {'name': 'Détection des tentatives d\'intrusion', 'ai': 'agentic', 'order': 3},
        ],
        'Analyse & Qualification IT': [
            {'name': 'Triage et qualification des alertes SIEM', 'ai': 'agentic', 'order': 1},
            {'name': 'Investigation forensique automatisée', 'ai': 'agentic', 'order': 2},
            {'name': 'Escalade vers le RSSI pour incidents critiques', 'ai': 'human', 'order': 3},
        ],
        'Réponse & Prévention IT': [
            {'name': 'Confinement et remédiation automatiques', 'ai': 'agentic', 'order': 1},
            {'name': 'Gestion des vulnérabilités et patches', 'ai': 'agentic', 'order': 2},
            {'name': 'Durcissement et renforcement des configurations', 'ai': 'agentic', 'order': 3},
            {'name': 'Rapport de conformité ISO 27001 / NIS2', 'ai': 'genai', 'order': 4},
        ],
        # COMPTES CLIENTS (AR)
        'Facturation Client': [
            {'name': 'Génération automatisée des factures clients', 'ai': 'agentic', 'order': 1},
            {'name': 'Envoi multicanal et dématérialisation', 'ai': 'agentic', 'order': 2},
            {'name': 'Gestion des avoirs et rectifications', 'ai': 'agentic', 'order': 3},
        ],
        'Recouvrement': [
            {'name': 'Détection des factures échues et relances auto', 'ai': 'agentic', 'order': 1},
            {'name': 'Séquence de relances multicanal (email, SMS, courrier)', 'ai': 'agentic', 'order': 2},
            {'name': 'Négociation d\'un plan de paiement échelonné', 'ai': 'human', 'order': 3},
            {'name': 'Scoring du risque de crédit client', 'ai': 'agentic', 'order': 4},
        ],
        'Litiges & Contentieux AR': [
            {'name': 'Identification et qualification des litiges', 'ai': 'agentic', 'order': 1},
            {'name': 'Médiation et résolution amiable', 'ai': 'human', 'order': 2},
            {'name': 'Transmission au contentieux si nécessaire', 'ai': 'agentic', 'order': 3},
            {'name': 'Reporting du DRO et aging des créances', 'ai': 'genai', 'order': 4},
        ],
        # CONTRÔLE DE GESTION
        'Budget & Prévisions': [
            {'name': 'Collecte des données budgétaires par entité', 'ai': 'agentic', 'order': 1},
            {'name': 'Construction du budget consolidé', 'ai': 'human', 'order': 2},
            {'name': 'Prévisions glissantes avec modèles prédictifs', 'ai': 'agentic', 'order': 3},
        ],
        'Reporting de Gestion': [
            {'name': 'Extraction et consolidation des données de gestion', 'ai': 'agentic', 'order': 1},
            {'name': 'Génération automatique des tableaux de bord', 'ai': 'genai', 'order': 2},
            {'name': 'Commentaires narratifs sur les performances (LLM)', 'ai': 'genai', 'order': 3},
        ],
        'Analyse des Écarts': [
            {'name': 'Calcul et décomposition des écarts budget/réel', 'ai': 'agentic', 'order': 1},
            {'name': 'Identification des causes racines des dérives', 'ai': 'agentic', 'order': 2},
            {'name': 'Recommandations d\'actions correctives', 'ai': 'genai', 'order': 3},
            {'name': 'Présentation au COMEX et décisions', 'ai': 'human', 'order': 4},
        ],
    },
    'agent_families': [
        {'name': 'Agents Intelligence & Analyse', 'description': 'Agents spécialisés dans la collecte, l\'analyse de données et la prise de décision basée sur les données', 'color': '#3B82F6', 'icon': 'brain'},
        {'name': 'Agents Engagement Client', 'description': 'Agents en interaction directe avec les clients via divers canaux de communication', 'color': '#8B5CF6', 'icon': 'message-circle'},
        {'name': 'Agents Sécurité & Conformité', 'description': 'Agents dédiés à la sécurité applicative, au monitoring et à la conformité réglementaire', 'color': '#10B981', 'icon': 'shield'},
        {'name': 'Agents Financiers & Opérationnels', 'description': 'Agents gérant les processus financiers, la comptabilité et les opérations back-office', 'color': '#F59E0B', 'icon': 'dollar-sign'},
        {'name': 'Agents Orchestrateurs', 'description': 'Agents de haut niveau coordonnant les autres agents et les workflows bout-en-bout', 'color': '#EF4444', 'icon': 'git-merge'},
        {'name': 'Agents Utilitaires', 'description': 'Services agents transverses réutilisables par tous les processus', 'color': '#6B7280', 'icon': 'tool'},
    ],
    'agents': [
        # Orchestrators
        {'name': 'Plateforme IA Telecom', 'type': 'super_orchestrator', 'family': 'Agents Orchestrateurs', 'domain': None, 'process': None,
         'description': 'Orchestrateur principal coordonnant l\'ensemble des domaines et agents IA', 'capabilities': 'Orchestration globale, gouvernance IA, monitoring transverse'},
        {'name': 'Orchestrateur Grand Public', 'type': 'orchestrator', 'family': 'Agents Orchestrateurs', 'domain': 'B2C', 'process': None,
         'description': 'Coordonne tous les processus IA liés aux clients Grand Public', 'capabilities': 'Orchestration B2C, gestion des workflows client'},
        {'name': 'Orchestrateur Entreprises', 'type': 'orchestrator', 'family': 'Agents Orchestrateurs', 'domain': 'B2B', 'process': None,
         'description': 'Pilote les processus IA dédiés aux clients Entreprises', 'capabilities': 'Orchestration B2B, gestion des comptes entreprise'},
        {'name': 'Orchestrateur Finance', 'type': 'orchestrator', 'family': 'Agents Orchestrateurs', 'domain': 'FIN', 'process': None,
         'description': 'Coordonne les agents du domaine Finance et comptabilité', 'capabilities': 'Orchestration Finance, contrôle des flux de paiement'},
        {'name': 'Orchestrateur IT/DevSecOps', 'type': 'orchestrator', 'family': 'Agents Orchestrateurs', 'domain': 'IT', 'process': None,
         'description': 'Pilote les pipelines DevSecOps et les agents IT', 'capabilities': 'Orchestration CI/CD, gestion des déploiements'},
        {'name': 'Orchestrateur Réseau', 'type': 'orchestrator', 'family': 'Agents Orchestrateurs', 'domain': 'NET', 'process': None,
         'description': 'Coordonne la surveillance et l\'optimisation réseau', 'capabilities': 'Orchestration NOC, gestion des incidents réseau'},
        # B2C Specialized
        {'name': 'Agent Détection Churn', 'type': 'specialized', 'family': 'Agents Intelligence & Analyse', 'domain': 'B2C', 'process': 'Gestion du Churn B2C',
         'description': 'Calcule en continu les scores de propension au churn via modèles ML', 'capabilities': 'ML scoring, analyse comportementale, segmentation'},
        {'name': 'Agent Offres Personnalisées', 'type': 'specialized', 'family': 'Agents Engagement Client', 'domain': 'B2C', 'process': 'Gestion du Churn B2C',
         'description': 'Génère des offres de rétention personnalisées par segment client', 'capabilities': 'Génération d\'offres, personnalisation, LLM'},
        {'name': 'Agent Communication Multicanal', 'type': 'specialized', 'family': 'Agents Engagement Client', 'domain': 'B2C', 'process': 'Gestion du Churn B2C',
         'description': 'Orchestre les campagnes de contact sur tous les canaux (SMS, email, app)', 'capabilities': 'Campagnes multicanal, orchestration, A/B testing'},
        {'name': 'Agent Chatbot Rétention', 'type': 'specialized', 'family': 'Agents Engagement Client', 'domain': 'B2C', 'process': 'Gestion du Churn B2C',
         'description': 'Interagit avec les clients via chat pour présenter les offres de rétention', 'capabilities': 'Conversation, compréhension d\'intention, escalade'},
        {'name': 'Agent KPI Rétention', 'type': 'specialized', 'family': 'Agents Intelligence & Analyse', 'domain': 'B2C', 'process': 'Gestion du Churn B2C',
         'description': 'Surveille et analyse les indicateurs de performance de rétention', 'capabilities': 'Monitoring KPI, analyse de tendances, alertes'},
        # B2B Specialized
        {'name': 'Agent Analyse Winback', 'type': 'specialized', 'family': 'Agents Intelligence & Analyse', 'domain': 'B2B', 'process': 'Winback B2B',
         'description': 'Analyse le portefeuille résilié et score les opportunités de reconquête', 'capabilities': 'Scoring winback, analyse concurrentielle, priorisation'},
        {'name': 'Agent Proposition Commerciale', 'type': 'specialized', 'family': 'Agents Engagement Client', 'domain': 'B2B', 'process': 'Winback B2B',
         'description': 'Génère des propositions commerciales sur mesure pour les comptes cibles', 'capabilities': 'Génération de propositions, contextualisation, LLM'},
        {'name': 'Agent Génération Contrats', 'type': 'specialized', 'family': 'Agents Intelligence & Analyse', 'domain': 'B2B', 'process': 'Winback B2B',
         'description': 'Rédige automatiquement les contrats B2B à partir des termes négociés', 'capabilities': 'Génération de contrats, LLM, clause management'},
        {'name': 'Agent Activation Services B2B', 'type': 'specialized', 'family': 'Agents Financiers & Opérationnels', 'domain': 'B2B', 'process': 'Winback B2B',
         'description': 'Orchestre la réactivation technique des services pour les comptes reconquis', 'capabilities': 'Provisioning, orchestration technique, validation'},
        # DevSecOps Specialized
        {'name': 'Agent Revue de Code', 'type': 'specialized', 'family': 'Agents Sécurité & Conformité', 'domain': 'IT', 'process': 'DevSecOps',
         'description': 'Analyse automatiquement la qualité et la sécurité du code source', 'capabilities': 'SAST, revue de code, détection de vulnérabilités'},
        {'name': 'Agent Tests Automatisés', 'type': 'specialized', 'family': 'Agents Sécurité & Conformité', 'domain': 'IT', 'process': 'DevSecOps',
         'description': 'Génère et exécute les tests unitaires, d\'intégration et de sécurité', 'capabilities': 'Test generation, DAST, coverage analysis'},
        {'name': 'Agent CI/CD Pipeline', 'type': 'specialized', 'family': 'Agents Sécurité & Conformité', 'domain': 'IT', 'process': 'DevSecOps',
         'description': 'Pilote les pipelines de déploiement continu avec gestion des rollbacks', 'capabilities': 'CI/CD orchestration, IaC, rollback automatique'},
        {'name': 'Agent Incident Sécurité', 'type': 'specialized', 'family': 'Agents Sécurité & Conformité', 'domain': 'IT', 'process': 'DevSecOps',
         'description': 'Détecte et répond automatiquement aux incidents de sécurité applicatifs', 'capabilities': 'SIEM, réponse aux incidents, forensics'},
        # Finance Specialized
        {'name': 'Agent Capture Factures', 'type': 'specialized', 'family': 'Agents Financiers & Opérationnels', 'domain': 'FIN', 'process': 'Comptes Fournisseurs',
         'description': 'Capture et extrait intelligemment les données des factures fournisseurs', 'capabilities': 'OCR, extraction LLM, multi-format (PDF, EDI, XML)'},
        {'name': 'Agent Rapprochement PO', 'type': 'specialized', 'family': 'Agents Financiers & Opérationnels', 'domain': 'FIN', 'process': 'Comptes Fournisseurs',
         'description': 'Effectue le rapprochement automatique entre factures et bons de commande', 'capabilities': 'Matching, validation des montants, gestion des écarts'},
        {'name': 'Agent Paiement & Réconciliation', 'type': 'specialized', 'family': 'Agents Financiers & Opérationnels', 'domain': 'FIN', 'process': 'Comptes Fournisseurs',
         'description': 'Exécute les paiements et réconcilie les flux bancaires', 'capabilities': 'Virements bancaires, réconciliation, trésorerie'},
        {'name': 'Agent Reporting Financier', 'type': 'specialized', 'family': 'Agents Financiers & Opérationnels', 'domain': 'FIN', 'process': 'Comptes Fournisseurs',
         'description': 'Génère les rapports financiers, prévisions et tableaux de bord', 'capabilities': 'Reporting, prévisions, LLM narratif'},
        # Network Specialized
        {'name': 'Agent Surveillance Réseau', 'type': 'specialized', 'family': 'Agents Intelligence & Analyse', 'domain': 'NET', 'process': 'Gestion des Incidents Réseau',
         'description': 'Surveille en temps réel l\'ensemble de l\'infrastructure réseau', 'capabilities': 'Monitoring temps réel, corrélation d\'alertes, AIOps'},
        {'name': 'Agent Diagnostic RCA', 'type': 'specialized', 'family': 'Agents Intelligence & Analyse', 'domain': 'NET', 'process': 'Gestion des Incidents Réseau',
         'description': 'Analyse automatiquement la cause racine des incidents réseau', 'capabilities': 'Root cause analysis, knowledge graph, ML'},
        # Utility Agents
        {'name': 'Agent Notification & Messaging', 'type': 'utility', 'family': 'Agents Utilitaires', 'domain': None, 'process': None,
         'description': 'Service transverse de notification via tous les canaux (email, SMS, Teams)', 'capabilities': 'Email, SMS, push, Teams, Slack'},
        {'name': 'Agent Data Retrieval', 'type': 'utility', 'family': 'Agents Utilitaires', 'domain': None, 'process': None,
         'description': 'Accès unifié aux données de l\'entreprise (CRM, ERP, BSS, OSS)', 'capabilities': 'API gateway, CRM, ERP, data lake, caching'},
        {'name': 'Agent Génération de Rapports', 'type': 'utility', 'family': 'Agents Utilitaires', 'domain': None, 'process': None,
         'description': 'Génère des rapports narratifs et tableaux de bord à la demande', 'capabilities': 'LLM narratif, visualisations, PDF, PowerPoint'},
        {'name': 'Agent Authentification & Sécurité', 'type': 'utility', 'family': 'Agents Utilitaires', 'domain': None, 'process': None,
         'description': 'Gère l\'authentification, les autorisations et la traçabilité des agents', 'capabilities': 'IAM, RBAC, audit trail, chiffrement'},
        {'name': 'Agent Traitement Langage Naturel', 'type': 'utility', 'family': 'Agents Utilitaires', 'domain': None, 'process': None,
         'description': 'Service NLP transverse : analyse sémantique, résumé, extraction d\'entités', 'capabilities': 'NLP, embeddings, résumé, extraction, classification'},
    ],
    'connections': [
        # Super orchestrator → domain orchestrators
        ('Plateforme IA Telecom', 'Orchestrateur Grand Public'),
        ('Plateforme IA Telecom', 'Orchestrateur Entreprises'),
        ('Plateforme IA Telecom', 'Orchestrateur Finance'),
        ('Plateforme IA Telecom', 'Orchestrateur IT/DevSecOps'),
        ('Plateforme IA Telecom', 'Orchestrateur Réseau'),
        # Domain orchestrators → specialized
        ('Orchestrateur Grand Public', 'Agent Détection Churn'),
        ('Orchestrateur Grand Public', 'Agent Offres Personnalisées'),
        ('Orchestrateur Grand Public', 'Agent Communication Multicanal'),
        ('Orchestrateur Grand Public', 'Agent Chatbot Rétention'),
        ('Orchestrateur Grand Public', 'Agent KPI Rétention'),
        ('Orchestrateur Entreprises', 'Agent Analyse Winback'),
        ('Orchestrateur Entreprises', 'Agent Proposition Commerciale'),
        ('Orchestrateur Entreprises', 'Agent Génération Contrats'),
        ('Orchestrateur Entreprises', 'Agent Activation Services B2B'),
        ('Orchestrateur Finance', 'Agent Capture Factures'),
        ('Orchestrateur Finance', 'Agent Rapprochement PO'),
        ('Orchestrateur Finance', 'Agent Paiement & Réconciliation'),
        ('Orchestrateur Finance', 'Agent Reporting Financier'),
        ('Orchestrateur IT/DevSecOps', 'Agent Revue de Code'),
        ('Orchestrateur IT/DevSecOps', 'Agent Tests Automatisés'),
        ('Orchestrateur IT/DevSecOps', 'Agent CI/CD Pipeline'),
        ('Orchestrateur IT/DevSecOps', 'Agent Incident Sécurité'),
        ('Orchestrateur Réseau', 'Agent Surveillance Réseau'),
        ('Orchestrateur Réseau', 'Agent Diagnostic RCA'),
        # Specialized → utility
        ('Agent Détection Churn', 'Agent Data Retrieval'),
        ('Agent Offres Personnalisées', 'Agent Traitement Langage Naturel'),
        ('Agent Communication Multicanal', 'Agent Notification & Messaging'),
        ('Agent Chatbot Rétention', 'Agent Traitement Langage Naturel'),
        ('Agent KPI Rétention', 'Agent Génération de Rapports'),
        ('Agent Analyse Winback', 'Agent Data Retrieval'),
        ('Agent Proposition Commerciale', 'Agent Traitement Langage Naturel'),
        ('Agent Génération Contrats', 'Agent Traitement Langage Naturel'),
        ('Agent Capture Factures', 'Agent Traitement Langage Naturel'),
        ('Agent Paiement & Réconciliation', 'Agent Notification & Messaging'),
        ('Agent Reporting Financier', 'Agent Génération de Rapports'),
        ('Agent Revue de Code', 'Agent Authentification & Sécurité'),
        ('Agent Incident Sécurité', 'Agent Notification & Messaging'),
        ('Agent Surveillance Réseau', 'Agent Notification & Messaging'),
        ('Agent Diagnostic RCA', 'Agent Data Retrieval'),
        # Cross-domain connections
        ('Agent Détection Churn', 'Agent Surveillance Réseau'),
        ('Agent Revue de Code', 'Agent Tests Automatisés'),
        ('Agent Tests Automatisés', 'Agent CI/CD Pipeline'),
        ('Agent Capture Factures', 'Agent Rapprochement PO'),
        ('Agent Rapprochement PO', 'Agent Paiement & Réconciliation'),
    ],
}

# ==================== DATABASE HELPERS ====================
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if os.path.exists(DATABASE):
        return
    conn = get_db()
    conn.executescript(SCHEMA)

    # Insert domains
    domain_ids = {}
    for d in SEED['domains']:
        cur = conn.execute(
            'INSERT INTO domains (name, code, description, color, etom_layer, icon) VALUES (?,?,?,?,?,?)',
            (d['name'], d['code'], d['description'], d['color'], d['etom_layer'], d['icon'])
        )
        domain_ids[d['code']] = cur.lastrowid

    # Insert processes
    process_ids = {}
    for p in SEED['processes']:
        did = domain_ids[p['domain_code']]
        cur = conn.execute(
            'INSERT INTO processes (domain_id, name, description) VALUES (?,?,?)',
            (did, p['name'], p['description'])
        )
        process_ids[p['name']] = cur.lastrowid

    # Insert macro steps
    step_ids = {}
    for pname, steps in SEED['macro_steps'].items():
        pid = process_ids.get(pname)
        if not pid:
            continue
        for s in steps:
            cur = conn.execute(
                'INSERT INTO macro_steps (process_id, name, description, order_num) VALUES (?,?,?,?)',
                (pid, s['name'], s['description'], s['order'])
            )
            step_ids[s['name']] = cur.lastrowid

    # Insert activities
    for sname, acts in SEED['activities'].items():
        sid = step_ids.get(sname)
        if not sid:
            continue
        for a in acts:
            conn.execute(
                'INSERT INTO activities (macro_step_id, name, ai_classification, order_num) VALUES (?,?,?,?)',
                (sid, a['name'], a['ai'], a['order'])
            )

    # Insert agent families
    family_ids = {}
    for f in SEED['agent_families']:
        cur = conn.execute(
            'INSERT INTO agent_families (name, description, color, icon) VALUES (?,?,?,?)',
            (f['name'], f['description'], f['color'], f['icon'])
        )
        family_ids[f['name']] = cur.lastrowid

    # Insert agents
    agent_ids = {}
    for ag in SEED['agents']:
        did = domain_ids.get(ag['domain']) if ag['domain'] else None
        pid = process_ids.get(ag['process']) if ag['process'] else None
        fid = family_ids.get(ag['family'])
        cur = conn.execute(
            'INSERT INTO agents (name, type, description, domain_id, process_id, family_id, capabilities) VALUES (?,?,?,?,?,?,?)',
            (ag['name'], ag['type'], ag['description'], did, pid, fid, ag['capabilities'])
        )
        agent_ids[ag['name']] = cur.lastrowid

    # Insert connections
    for src, tgt in SEED['connections']:
        sid = agent_ids.get(src)
        tid = agent_ids.get(tgt)
        if sid and tid:
            conn.execute('INSERT INTO agent_connections (source_id, target_id) VALUES (?,?)', (sid, tid))

    conn.commit()
    conn.close()
    print("Database initialized successfully."  )

# ==================== API ROUTES ====================
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/domains')
def api_domains():
    conn = get_db()
    rows = conn.execute('''
        SELECT d.*, COUNT(p.id) as process_count
        FROM domains d LEFT JOIN processes p ON p.domain_id = d.id
        GROUP BY d.id ORDER BY d.etom_layer, d.name
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/processes')
def api_processes():
    domain_id = request.args.get('domain_id')
    conn = get_db()
    if domain_id:
        rows = conn.execute('SELECT p.*, d.name as domain_name, d.color as domain_color, d.code as domain_code FROM processes p JOIN domains d ON d.id=p.domain_id WHERE p.domain_id=? ORDER BY p.name', (domain_id,)).fetchall()
    else:
        rows = conn.execute('SELECT p.*, d.name as domain_name, d.color as domain_color, d.code as domain_code FROM processes p JOIN domains d ON d.id=p.domain_id ORDER BY d.etom_layer, p.name').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/processes/<int:pid>/detail')
def api_process_detail(pid):
    conn = get_db()
    proc = conn.execute('SELECT p.*, d.name as domain_name, d.color as domain_color, d.code as domain_code FROM processes p JOIN domains d ON d.id=p.domain_id WHERE p.id=?', (pid,)).fetchone()
    if not proc:
        conn.close()
        return jsonify({'error': 'not found'}), 404

    steps = conn.execute('SELECT * FROM macro_steps WHERE process_id=? ORDER BY order_num', (pid,)).fetchall()
    result = dict(proc)
    result['steps'] = []
    for s in steps:
        s_dict = dict(s)
        acts = conn.execute('SELECT * FROM activities WHERE macro_step_id=? ORDER BY order_num', (s['id'],)).fetchall()
        s_dict['activities'] = [dict(a) for a in acts]
        result['steps'].append(s_dict)
    conn.close()
    return jsonify(result)

@app.route('/api/activities/<int:aid>/classify', methods=['PUT'])
def api_classify_activity(aid):
    data = request.get_json()
    classification = data.get('classification')
    if classification not in ('genai', 'agentic', 'human'):
        return jsonify({'error': 'invalid classification'}), 400
    conn = get_db()
    conn.execute('UPDATE activities SET ai_classification=? WHERE id=?', (classification, aid))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'id': aid, 'classification': classification})

@app.route('/api/agents')
def api_agents():
    conn = get_db()
    rows = conn.execute('''
        SELECT a.*, f.name as family_name, f.color as family_color, f.icon as family_icon,
               d.name as domain_name, d.color as domain_color, d.code as domain_code,
               p.name as process_name
        FROM agents a
        LEFT JOIN agent_families f ON f.id=a.family_id
        LEFT JOIN domains d ON d.id=a.domain_id
        LEFT JOIN processes p ON p.id=a.process_id
        ORDER BY a.type, a.name
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/agents/graph')
def api_agent_graph():
    conn = get_db()
    agents = conn.execute('''
        SELECT a.id, a.name, a.type, a.description,
               f.name as family_name, f.color as family_color,
               d.name as domain_name, d.color as domain_color, d.code as domain_code
        FROM agents a
        LEFT JOIN agent_families f ON f.id=a.family_id
        LEFT JOIN domains d ON d.id=a.domain_id
    ''').fetchall()
    connections = conn.execute('SELECT source_id, target_id, connection_type FROM agent_connections').fetchall()
    conn.close()
    return jsonify({
        'nodes': [dict(a) for a in agents],
        'links': [dict(c) for c in connections]
    })

@app.route('/api/agent-families')
def api_agent_families():
    conn = get_db()
    families = conn.execute('SELECT * FROM agent_families ORDER BY name').fetchall()
    result = []
    for f in families:
        f_dict = dict(f)
        agents = conn.execute('''
            SELECT a.id, a.name, a.type, a.description, a.capabilities,
                   d.name as domain_name, d.color as domain_color,
                   p.name as process_name
            FROM agents a
            LEFT JOIN domains d ON d.id=a.domain_id
            LEFT JOIN processes p ON p.id=a.process_id
            WHERE a.family_id=?
            ORDER BY a.type, a.name
        ''', (f['id'],)).fetchall()
        f_dict['agents'] = [dict(a) for a in agents]
        f_dict['agent_count'] = len(f_dict['agents'])
        result.append(f_dict)
    conn.close()
    return jsonify(result)

@app.route('/api/architecture')
def api_architecture():
    conn = get_db()
    # Build hierarchical architecture
    super_orch = conn.execute('''
        SELECT a.*, f.color as family_color
        FROM agents a LEFT JOIN agent_families f ON f.id=a.family_id
        WHERE a.type='super_orchestrator'
    ''').fetchall()

    domain_orchs = conn.execute('''
        SELECT a.*, d.name as domain_name, d.color as domain_color, d.code as domain_code, f.color as family_color
        FROM agents a
        LEFT JOIN domains d ON d.id=a.domain_id
        LEFT JOIN agent_families f ON f.id=a.family_id
        WHERE a.type='orchestrator'
        ORDER BY d.name
    ''').fetchall()

    specialized = conn.execute('''
        SELECT a.*, d.name as domain_name, d.color as domain_color, d.code as domain_code,
               f.name as family_name, f.color as family_color,
               p.name as process_name
        FROM agents a
        LEFT JOIN domains d ON d.id=a.domain_id
        LEFT JOIN agent_families f ON f.id=a.family_id
        LEFT JOIN processes p ON p.id=a.process_id
        WHERE a.type='specialized'
        ORDER BY d.name, a.name
    ''').fetchall()

    utilities = conn.execute('''
        SELECT a.*, f.name as family_name, f.color as family_color
        FROM agents a LEFT JOIN agent_families f ON f.id=a.family_id
        WHERE a.type='utility'
        ORDER BY a.name
    ''').fetchall()

    # Stats
    stats = conn.execute('''
        SELECT ai_classification, COUNT(*) as count FROM activities GROUP BY ai_classification
    ''').fetchall()

    conn.close()
    return jsonify({
        'super_orchestrators': [dict(r) for r in super_orch],
        'orchestrators': [dict(r) for r in domain_orchs],
        'specialized_agents': [dict(r) for r in specialized],
        'utility_agents': [dict(r) for r in utilities],
        'stats': {r['ai_classification']: r['count'] for r in stats}
    })

@app.route('/api/stats')
def api_stats():
    conn = get_db()
    domains = conn.execute('SELECT COUNT(*) as c FROM domains').fetchone()['c']
    processes = conn.execute('SELECT COUNT(*) as c FROM processes').fetchone()['c']
    activities = conn.execute('SELECT COUNT(*) as c FROM activities').fetchone()['c']
    agents = conn.execute('SELECT COUNT(*) as c FROM agents').fetchone()['c']
    cls = conn.execute('SELECT ai_classification, COUNT(*) as c FROM activities GROUP BY ai_classification').fetchall()
    conn.close()
    return jsonify({
        'domains': domains,
        'processes': processes,
        'activities': activities,
        'agents': agents,
        'classifications': {r['ai_classification']: r['c'] for r in cls}
    })

# ==================== MAIN ====================
if __name__ == '__main__':
    init_db()
    port = int(os.getenv("PORT", 5000))
    print("\nTelecom AI Platform demarree")
    print(f"Acces local : http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=True)
