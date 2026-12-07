workspace "Print shop on campus" "Online ordering and payment of printouts for the campus print shop." {

    model {
        customer = person "Customer" "Orders printouts, pays for them and follows their status"
        operator = person "Operator" "Prints paid orders and hands the printouts over"

        printShop = softwareSystem "Print shop on campus" "Orders, payments and the queue of printouts of one campus print shop" {
            webApp = container "Web App" "Pages where customers order and operators work with the queue" "HTML, JavaScript" "Browser"
            api = container "API" "Business rules of orders and payments, and the REST API" "Python"
            database = container "Database" "Orders, print items, paper formats, payments and people" "SQLite" "Database"
        }

        paymentProvider = softwareSystem "Payment Provider" "Takes online payments and refunds them" "External"

        customer -> webApp "Places orders, pays and follows their status with"
        operator -> webApp "Takes orders from the queue and hands them over with"
        webApp -> api "Calls" "JSON/HTTP"
        api -> database "Reads and writes" "SQL"
        api -> paymentProvider "Requests payments and refunds through" "HTTPS"
    }

    views {
        systemContext printShop "context" {
            include *
            autolayout tb
        }
        container printShop "containers" {
            include *
            autolayout tb
        }
        styles {
            element "Person" {
                shape Person
                background #08427b
                color #ffffff
            }
            element "Software System" {
                background #1168bd
                color #ffffff
            }
            element "External" {
                background #8a8a8a
                color #ffffff
            }
            element "Container" {
                background #438dd5
                color #ffffff
            }
            element "Database" {
                shape Cylinder
            }
            element "Browser" {
                shape WebBrowser
            }
        }
    }
}
