#!/usr/bin/env python3
"""
Populate company descriptions with longer short_description and key_products_services
"""

import os
from supabase import create_client, Client

# Company data with extended descriptions and key products/services
COMPANY_DATA = [
    {
        'ticker': 'AAPL',
        'short_description': 'Apple Inc. designs, manufactures, and markets smartphones, personal computers, tablets, wearables, and accessories worldwide. The company is renowned for its innovative ecosystem of hardware, software, and services, leading the premium consumer electronics market with iconic products that have redefined multiple industries.',
        'key_products_services': 'iPhone smartphones, Mac computers, iPad tablets, Apple Watch, AirPods, iOS/macOS software, App Store, iCloud services'
    },
    {
        'ticker': 'MSFT',
        'short_description': 'Microsoft Corporation develops, licenses, and supports software, services, devices, and solutions worldwide. As a global technology leader, Microsoft powers digital transformation for businesses and individuals through cloud computing, productivity software, gaming, and artificial intelligence innovations.',
        'key_products_services': 'Windows OS, Office 365, Azure cloud platform, LinkedIn, Xbox gaming, Teams collaboration, GitHub, AI services'
    },
    {
        'ticker': 'GOOGL',
        'short_description': 'Alphabet Inc., through its subsidiaries including Google, offers online advertising, search engine technology, cloud computing, software, and hardware. The company dominates internet search and digital advertising while expanding into AI, autonomous vehicles, and other cutting-edge technologies.',
        'key_products_services': 'Google Search, YouTube, Android OS, Google Cloud, Chrome browser, Gmail, Google Ads, Waymo self-driving'
    },
    {
        'ticker': 'META',
        'short_description': 'Meta Platforms Inc. builds technologies that help people connect, find communities, and grow businesses through social media and virtual reality platforms. The company is pioneering the metaverse while maintaining leadership in social networking and digital advertising.',
        'key_products_services': 'Facebook, Instagram, WhatsApp, Messenger, Meta Quest VR, Reels, Marketplace, metaverse technologies'
    },
    {
        'ticker': 'NVDA',
        'short_description': 'NVIDIA Corporation designs and manufactures graphics processing units (GPUs) and related technologies for gaming, professional visualization, data centers, and automotive markets. The company has become central to AI computing infrastructure, powering machine learning and generative AI applications worldwide.',
        'key_products_services': 'GeForce gaming GPUs, Data center AI chips (H100, A100), CUDA software, RTX graphics, Omniverse platform'
    },
    {
        'ticker': 'TSLA',
        'short_description': 'Tesla Inc. designs, develops, manufactures, and sells electric vehicles, energy storage systems, and solar products. The company is revolutionizing transportation and energy with its vertically integrated approach to sustainable technology and autonomous driving capabilities.',
        'key_products_services': 'Model S/3/X/Y electric vehicles, Cybertruck, Energy storage (Powerwall, Megapack), Solar panels/roof, Supercharger network'
    },
    {
        'ticker': 'AMZN',
        'short_description': 'Amazon.com Inc. operates as an online retailer and cloud services provider globally. The company has transformed from an online bookstore into a technology giant offering e-commerce, cloud computing, digital streaming, artificial intelligence, and logistics services.',
        'key_products_services': 'E-commerce marketplace, AWS cloud services, Prime membership, Alexa/Echo devices, Prime Video, Whole Foods'
    },
    {
        'ticker': 'XOM',
        'short_description': 'Exxon Mobil Corporation explores, produces, and sells crude oil, natural gas, and petroleum products worldwide. As one of the largest publicly traded oil companies, it operates across the entire petroleum value chain while investing in lower-emission solutions.',
        'key_products_services': 'Crude oil production (4M barrels/day), Natural gas, Refined products (gasoline, diesel), Chemicals, Low carbon solutions'
    },
    {
        'ticker': 'JPM',
        'short_description': 'JPMorgan Chase & Co. operates as a financial services company worldwide, providing investment banking, financial services for consumers and businesses, financial transaction processing, and asset management. It is the largest bank in the United States by assets.',
        'key_products_services': 'Investment banking, Commercial banking, Asset management ($3T AUM), Credit cards (Chase), Wealth management, Trading services'
    },
    {
        'ticker': 'WMT',
        'short_description': 'Walmart Inc. operates retail stores, wholesale clubs, and e-commerce websites globally. As the world\'s largest retailer, Walmart serves millions of customers daily through its vast network of stores and growing digital presence, focusing on everyday low prices.',
        'key_products_services': 'Retail supercenters (4,600+ US stores), Sam\'s Club membership warehouses, Walmart.com, Grocery pickup/delivery, Walmart+ membership'
    },
    {
        'ticker': 'V',
        'short_description': 'Visa Inc. operates as a payments technology company worldwide, facilitating digital payments among consumers, merchants, financial institutions, and government entities. The company\'s network processes trillions in payment volume annually across 200+ countries.',
        'key_products_services': 'Payment processing network, Credit/debit card services, Digital wallet solutions, B2B payment platforms, Fraud prevention services'
    },
    {
        'ticker': 'UNH',
        'short_description': 'UnitedHealth Group Incorporated operates as a diversified health care company offering health care coverage, software, and data analytics through two platforms: UnitedHealthcare and Optum. It serves millions of members with insurance and health services.',
        'key_products_services': 'Health insurance plans, Medicare Advantage, Optum pharmacy benefits, Healthcare analytics, Primary care services (Optum Care)'
    },
    {
        'ticker': 'MA',
        'short_description': 'Mastercard Incorporated provides payment processing services globally, connecting consumers, financial institutions, merchants, governments, and businesses. The company enables electronic payments and provides value-added services including fraud prevention and data analytics.',
        'key_products_services': 'Payment card processing, Cross-border payments, Digital payment solutions, Cybersecurity services, Data analytics and consulting'
    },
    {
        'ticker': 'HD',
        'short_description': 'The Home Depot Inc. operates as a home improvement retailer, offering building materials, home improvement products, lawn and garden products, and décor products. It serves both do-it-yourself customers and professional contractors.',
        'key_products_services': 'Building materials, Tools and hardware, Appliances, Garden supplies, Professional contractor services, Installation services'
    },
    {
        'ticker': 'PG',
        'short_description': 'The Procter & Gamble Company provides branded consumer packaged goods to consumers globally. The company operates through multiple segments including Beauty, Grooming, Health Care, Fabric & Home Care, and Baby, Feminine & Family Care.',
        'key_products_services': 'Tide detergent, Pampers diapers, Gillette razors, Oral-B toothbrushes, Head & Shoulders shampoo, Charmin, Bounty'
    },
    {
        'ticker': 'CVX',
        'short_description': 'Chevron Corporation engages in integrated energy, chemicals, and petroleum operations worldwide. The company explores, produces, and transports crude oil and natural gas while manufacturing transportation fuels, lubricants, and petrochemicals.',
        'key_products_services': 'Oil and gas exploration/production, Refineries (1.2M barrels/day capacity), Chevron/Texaco gas stations, Renewable fuels, Chemicals'
    },
    {
        'ticker': 'ABBV',
        'short_description': 'AbbVie Inc. discovers, develops, manufactures, and sells pharmaceutical products worldwide. The company focuses on treating conditions in immunology, oncology, neuroscience, eye care, and aesthetics, with several blockbuster drugs in its portfolio.',
        'key_products_services': 'Humira (immunology), Skyrizi (dermatology), Rinvoq (rheumatoid arthritis), Botox (aesthetics), Oncology treatments, Neuroscience drugs'
    },
    {
        'ticker': 'COST',
        'short_description': 'Costco Wholesale Corporation operates membership warehouses offering branded and private-label products in bulk quantities. The company\'s business model focuses on high volume, low margins, and member loyalty, operating warehouses globally.',
        'key_products_services': 'Membership warehouse stores (870+ locations), Kirkland Signature private label, Gas stations, Optical/pharmacy services, E-commerce'
    },
    {
        'ticker': 'NFLX',
        'short_description': 'Netflix Inc. provides entertainment services through TV series, documentaries, and feature films across various genres and languages. The company pioneered streaming entertainment and continues to invest heavily in original content production worldwide.',
        'key_products_services': 'Streaming service (240M+ subscribers), Original content production, Global content library, Mobile gaming, DVD-by-mail (US)'
    },
    {
        'ticker': 'DIS',
        'short_description': 'The Walt Disney Company operates as an entertainment company worldwide through segments including Entertainment, Sports, and Experiences. Disney creates and distributes content through film studios, streaming services, television networks, and theme parks.',
        'key_products_services': 'Disney+ streaming, Theme parks (Disneyland, Disney World), Marvel/Pixar/Lucasfilm studios, ABC/ESPN networks, Cruise lines, Merchandise'
    }
]

def update_company_descriptions():
    # Initialize Supabase client
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    
    if not url or not key:
        print("❌ Error: SUPABASE_URL and SUPABASE_KEY environment variables must be set")
        return
    
    supabase: Client = create_client(url, key)
    
    print("🚀 Updating company descriptions and key products/services...")
    print("="*60)
    
    success_count = 0
    error_count = 0
    
    for company in COMPANY_DATA:
        try:
            # Update the company record
            response = supabase.table('companies').update({
                'short_description': company['short_description'],
                'key_products_services': company['key_products_services']
            }).eq('ticker', company['ticker']).execute()
            
            if response.data:
                print(f"✅ {company['ticker']}: Updated successfully")
                success_count += 1
            else:
                print(f"⚠️  {company['ticker']}: No matching record found")
                error_count += 1
                
        except Exception as e:
            print(f"❌ {company['ticker']}: Error - {str(e)}")
            error_count += 1
    
    print("="*60)
    print(f"✅ Successfully updated: {success_count} companies")
    if error_count > 0:
        print(f"❌ Errors encountered: {error_count} companies")
    
    # Verify a sample
    print("\n📋 Verifying sample (AAPL)...")
    try:
        sample = supabase.table('companies').select('ticker, short_description, key_products_services').eq('ticker', 'AAPL').single().execute()
        if sample.data:
            print(f"Ticker: {sample.data['ticker']}")
            print(f"Short description: {sample.data['short_description'][:100]}...")
            print(f"Key products: {sample.data['key_products_services']}")
    except Exception as e:
        print(f"Error verifying: {e}")

if __name__ == "__main__":
    update_company_descriptions()
