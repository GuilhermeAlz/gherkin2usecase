Feature: Activate/Deactivate Backup Light

    # Feature: Backup Light - FNV3.2 (F010520)
    # Feature Saga: https://ford.atlassian.net/browse/FNV23SWSOL-848
    # Link to Regulatory Requirements: https://ford-prod.jamacloud.com/perspective.req#/containers/8682037?projectId=114
    # Applicable Regulatory Requirements: FMVSS-108 / ECE-48
    # Link to FuSa Requirements: N/A - QM Feature
    # Link to CyberSecurity Requirements: N/A - Non-Cyber Relevant


    # Scenario_FNV23SWSOL848_001: While the ignition status is RUN, when the transmission gear is selected to Reverse, the Backup Light feature shall set the right and left rear reverse lamps to ON
    # Scenario_FNV23SWSOL848_002: While the ignition status is RUN, when the transmission gear is selected out of Reverse, the Backup Light feature shall set the right and left rear reverse lamps to OFF
    # Scenario_FNV23SWSOL848_003: While the ignition status is RUN, when ignition status changes out of RUN, the Backup Light feature shall set the right and left rear reverse lamps to OFF
    # Scenario_FNV23SWSOL848_004: While the ignition status is RUN, when the transmission gear shifts between non-Reverse gears, the Backup Light feature shall set the right and left rear reverse lamps to OFF
    # Scenario_FNV23SWSOL848_005: While the ignition status is OFF, when the transmission gear is selected to Reverse, the Backup Light feature shall set the right and left rear reverse lamps to OFF
 

    # Boundary User Inputs:
    # 1. ignitionStatus_userSelected
    # 2. TransmissionGear_userSelected

    # Boundary User Outputs:
    # 1. RightRear_ReverseLamp_isOn
    # 2. LeftRear_ReverseLamp_isOn

    Background:
        # BCM Method 3 Parameter 
        Given Service Configurations set "ReverseLightsOnTimeDelay_Cfg" to "0" msecs


    @Scenario_FNV23SWSOL848_001 @happy_path @regulatory @FMVSS108 @ECE48
    Scenario: While the ignition status is RUN, when the transmission gear is selected to Reverse, the Backup Light feature shall set the right and left rear reverse lamps to ON

        # Activate Backup Light when Shifting to Reverse

        # Regulation DOES NOT specifies latency of reverse lights function.
        # Below latency target value is based on measurements performed against previous Ford E/E vehicle topologies
        # and historically has satisfied customer experience with reverse lights function.
        # Latency target considered is the worst condition found. Any lower latency is preferable.

        # Add note on activation latency: Backup Light software historically implements a configurable parameter 
        # (ReverseLightsOnTimeDelay_Cfg) to delay light ACTIVATION only in 250 ms. It was designed to avoid flicker 
        # which can occur when the transmission lever (PRND shifter type) is moved from N through R into the P position or vice-versa.

        # NOTICE THAT FOR BELOW SCENARIO THIS M3 PARAMETER IS CONSIDERED CONFIGURABLE TO 0 MSECS. 
        # IT SHOULD AFFECT EXPECTED LATENCY TEST RESULT IF CONFIGURABLE DIFFERENT THAN THAT.

        Given the user sets ignition status to "RUN"
        When the user selected transmission gear in "Reverse"
        Then the Backup Light feature should set the right rear reverse lamp to "ON" within "500" msecs
        And the Backup Light feature should set the left rear reverse lamp to "ON" within "500" msecs


    @Scenario_FNV23SWSOL848_002 @happy_path @regulatory @FMVSS108 @ECE48
    Scenario Outline: While the ignition status is RUN, when the transmission gear is selected out of Reverse, the Backup Light feature shall set the right and left rear reverse lamps to OFF

        # Deactivate Backup Light when Shifting Out of Reverse

        # Regulation DOES NOT specifies latency of reverse lights function.
        # Below latency target value is based on measurements performed against previous Ford E/E vehicle topologies
        # and historically has satisfied customer experience with reverse lights function.
        # Latency target considered is the worst condition found. Any lower latency is preferable.

        Given the user sets ignition status to "RUN"
        And the user selected transmission gear in "Reverse"
        When the user selected transmission gear in "<gear_state>"
        Then the Backup Light feature should set the right rear reverse lamp to "OFF" within "500" msecs
        And the Backup Light feature should set the left rear reverse lamp to "OFF" within "500" msecs
        Examples:
            | gear_state |
            | Park       |
            | Neutral    |
            | Drive      |


    @Scenario_FNV23SWSOL848_003 @unhappy_path @regulatory @FMVSS108 @ECE48
    Scenario Outline: While the ignition status is RUN, when ignition status changes out of RUN, the Backup Light feature shall set the right and left rear reverse lamps to OFF

        # Deactivate Backup Light when ignition status changes out of RUN

        # Scenario might be impacted by Auto Park function in some vehicles
        # Changing gear precondition back to Park after ignition change to out of RUN is allowed 
        # and should be considered pass result as this is a expected cross-feature interaction

        Given the user sets ignition status to "RUN"
        And the user selected transmission gear in "Reverse"
        When the user sets ignition status to "<ignition_state>"
        Then the Backup Light feature should set the right rear reverse lamp to "OFF" within "500" msecs
        And the Backup Light feature should set the left rear reverse lamp to "OFF" within "500" msecs
        Examples:
            | ignition_state |
            | OFF            |
            | START          |
            | ACC            |


    @Scenario_FNV23SWSOL848_004 @unhappy_path
    Scenario Outline: While the ignition status is RUN, when the transmission gear shifts between non-Reverse gears, the Backup Light feature shall set the right and left rear reverse lamps to OFF
        
        # Backup Light remains Off when shifting between non-Reverse gears

        Given the user sets ignition status to "RUN"        
        And the user selected transmission gear in "<initial_gear_state>"
        When the user selected transmission gear in "<final_gear_state>"
        Then the Backup Light feature should set the right rear reverse lamp to "OFF" within "500" msecs
        And the Backup Light feature should set the left rear reverse lamp to "OFF" within "500" msecs
        Examples:
            | initial_gear_state | final_gear_state |
            | Drive              | Park             |
            | Drive              | Neutral          |
            | Park               | Drive            |
            | Park               | Neutral          |
            | Neutral            | Park             |
            | Neutral            | Drive            |


    @Scenario_FNV23SWSOL848_005 @unhappy_path
    Scenario: While the ignition status is OFF, when the transmission gear is selected to Reverse, the Backup Light feature shall set the right and left rear reverse lamps to OFF
        
        # Backup Lights Do Not Activate When Ignition is not RUN
        
        # Scenario to confirm that reverse lights do not activate out of RUN even when gear shifter is forced to Reverse. 
        # May not be applicable for some e-shifter variants which do not allow shifting while in ignition OFF.
        
        Given the user sets ignition status to "OFF"
        When the user selected transmission gear in "Reverse"
        Then the Backup Light feature should set the right rear reverse lamp to "OFF" within "500" msecs
        And the Backup Light feature should set the left rear reverse lamp to "OFF" within "500" msecs