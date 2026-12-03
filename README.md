# Northgate Campus IT Service Desk: Weekly Support Ticket and SLA Validator

Author: Durlav Bahadur Shrestha
Module: CYS403 / BCO403 System Automation (Level 4, Ravensbourne University London)

## Overview
This project automates the weekly Friday support ticket audit for Northgate Campus IT Service Desk. It validates exported ticket records from `data/tickets.csv`, applies SLA and duration settings from `config/settings.json`, logs every decision, and produces weekly summary reports without changing the original input file.

## Process Diagrams
- `diagrams/TicketAudit_AsIs.drawio` and `diagrams/TicketAudit_AsIs.png`: Manual Friday ticket checking and spreadsheet summary workflow.
- `diagrams/TicketAudit_ToBe.drawio` and `diagrams/TicketAudit_ToBe.png`: Automated ticket validation, SLA checking, and reporting workflow.
