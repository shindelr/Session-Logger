---
name: Issue template
about: Spec an issue for an automated workflow
title: ''
labels: ''
assignees: ''

---

*Created on:*
*Branch:*



**Behavior**
*User story:*

As an `actor`
I want a `feature`
So that `benefit`

*Acceptance criteria:*

  Scenario: Do not show balance if not logged in
    Given I am not logged on to the mobile banking app
    When I open the mobile banking app
    Then I can see a login page
    And I do not see account balance

  Scenario: Show balance on the accounts page after logging in
    Given I have just logged on to the mobile banking app
    When I load the accounts page
    Then I can see account balance for each of my accounts



**Technical specs**
*Existing solution?:*

*Suggested solution (model/schema, business logic, presentation, etc):*

*Suggested tests:*
