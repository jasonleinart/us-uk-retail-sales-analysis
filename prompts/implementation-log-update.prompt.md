---
name: implementation-log-update
description: Update /milestones/implementation_log.md for a completed task using a strict template.
inputs:
  - milestone_filename   # e.g., 01-data-ingestion.milestone.md
  - task_id              # e.g., 1.2
  - task_title           # e.g., Implement ONS CSV loader
  - date_iso             # YYYY-MM-DD
  - summary              # 2–5 sentences
  - files_modified       # list of "path — short change description"
  - key_decisions        # bullet list
  - demo_script          # runnable commands + expected outputs
  - proof                # paths to screenshots/logs or brief outputs
  - testing_notes        # tests added & edge cases

---

# Milestone: {{milestone_filename}}

## Summary

This log contains implementation updates tied to specific milestones and tasks:

- **Milestone {{milestone_filename}}**
  - Entry: {{date_iso}} - {{task_title}} (Tasks: {{task_id}})

## Entry: {{date_iso}} - {{task_title}}

### Scope

{{summary}}

### Files Created

{{#each files_modified}}
- {{this}}
{{/each}}

### Key Decisions

{{#if key_decisions}}
{{#each key_decisions}}
- {{this}}
{{/each}}
{{else}}
- None
{{/if}}

### Proof of Completion

{{#if proof}}
{{#each proof}}
- {{this}}
{{/each}}
{{else}}
- None
{{/if}}

### Demo Script

{{demo_script}}

### Test Coverage

{{testing_notes}}

### Definition of Done

✅ All tasks completed as per milestone checklist  
✅ Demo script functional  
✅ Proof artifacts provided  
✅ Testing notes documented  

---
Validation:
- [ ] Milestone header uses exact filename from /milestones
- [ ] Task ID & title match the milestone checklist
- [ ] Demo is runnable as-is and proves end-to-end behavior
- [ ] Every section present (use “None” if empty)