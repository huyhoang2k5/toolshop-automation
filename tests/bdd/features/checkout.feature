Feature: Customer purchase checkout workflow

  As a registered customer
  I want to search for an available product, add it to my shopping cart, sign in, confirm my billing address, and complete payment
  So that I can place an order and receive an invoice confirmation

  @bdd @ui @regression
  Scenario Outline: Customer purchases an available product end-to-end
    Given a registered customer test account exists
    And the customer is on the product catalog page
    When the customer searches for "<keyword>"
    And the customer selects an available matching product from the search results
    And the customer adds the selected product to the shopping cart
    Then the shopping cart should display the selected product with quantity 1
    And the shopping cart totals should match the selected product unit price
    When the customer proceeds from the cart to checkout
    And the customer signs in during checkout using their test account
    And the customer provides valid billing address details
    And the customer completes payment with "<payment_method>"
    Then the payment should be confirmed and an order invoice reference should be displayed

    Examples:
      | keyword | payment_method   |
      | pliers  | Cash on Delivery |
      | hammer  | Bank Transfer    |
