Feature: User Login
  As a registered user
  I want to log in to my account
  So that I can access my personal dashboard and manage my profile

  Scenario: Successful login with valid credentials
    Given I am on the login page
    When I enter my valid username "john.doe@example.com"
    And I enter my valid password "SecurePass123"
    And I click the "Login" button
    Then I should be redirected to my dashboard
    And I should see a welcome message "Welcome back, John!"

  Scenario: Failed login with invalid password
    Given I am on the login page
    When I enter my valid username "john.doe@example.com"
    And I enter an invalid password "WrongPassword"
    And I click the "Login" button
    Then I should see an error message "Invalid credentials"
    And I should remain on the login page

  Scenario: Failed login with non-existent user
    Given I am on the login page
    When I enter a non-existent username "unknown@example.com"
    And I enter any password "AnyPassword123"
    And I click the "Login" button
    Then I should see an error message "User not found"
    And I should remain on the login page
