Feature: Online Shopping Cart
  As an online shopper
  I want to manage items in my shopping cart
  So that I can review and modify my purchases before checkout

  Scenario: Add item to empty cart
    Given I am viewing the product catalog
    When I select a product "Wireless Headphones"
    And I click "Add to Cart"
    Then the item should appear in my cart
    And the cart count should show "1"

  Scenario: Remove item from cart
    Given I have items in my shopping cart
    When I click "Remove" next to an item
    Then the item should be removed from my cart
    And the cart total should be updated

  Scenario: Update item quantity
    Given I have an item in my cart with quantity "1"
    When I change the quantity to "3"
    And I click "Update"
    Then the cart should show quantity "3"
    And the item subtotal should be recalculated
