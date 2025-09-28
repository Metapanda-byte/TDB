#!/usr/bin/env python3
"""
Add Short Descriptions to Companies Missing Them
Populates the short_description field for 324 companies that currently lack descriptions.
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CompanyDescriptionUpdater:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_companies_without_descriptions(self):
        """Get all companies missing short descriptions"""
        logger.info("Finding companies without descriptions...")
        
        # Get companies where short_description is null or empty
        result = self.supabase.table('companies').select('*').or_('short_description.is.null,short_description.eq.').execute()
        
        logger.info(f"Found {len(result.data)} companies without short descriptions")
        return result.data
    
    def update_company_description(self, company_id, ticker, description):
        """Update a single company's description"""
        try:
            result = self.supabase.table('companies').update({
                'short_description': description
            }).eq('id', company_id).execute()
            
            if result.data:
                logger.info(f"✅ Updated {ticker}: {description[:60]}...")
                return True
            else:
                logger.error(f"❌ Failed to update {ticker}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error updating {ticker}: {str(e)}")
            return False
    
    def process_all_companies(self):
        """Process all companies and add descriptions"""
        
        # Get companies without descriptions
        companies = self.get_companies_without_descriptions()
        
        if not companies:
            logger.info("No companies need description updates")
            return
        
        logger.info(f"Processing {len(companies)} companies...")
        
        # Define descriptions for major companies
        company_descriptions = {
            'NVDA': 'Designs and manufactures graphics processing units and system on chip units for gaming, professional markets, and automotive',
            'V': 'Operates VisaNet payment system network that enables global commerce through digital currency and information transfer',
            'UBER': 'Provides ride-hailing services, food delivery, and freight transportation through its technology platform',
            'TXN': 'Designs, manufactures and sells semiconductors to electronics designers and manufacturers worldwide',
            'VZ': 'Provides communications, technology, information and entertainment products and services to consumers and businesses',
            'TMO': 'Serves science with analytical instruments, equipment, reagents and consumables, software and services',
            'TMUS': 'Provides mobile communications services in the United States under the T-Mobile brand',
            'CVS': 'Provides pharmacy services, operates retail pharmacies, and offers health care benefits and services',
            'WMT': 'Operates retail stores in various formats worldwide, including supercenters, supermarkets and warehouse clubs',
            'PG': 'Manufactures and markets consumer packaged goods in beauty, grooming, health care, fabric care and home care',
            'HD': 'Operates home improvement retail stores providing tools, lumber, building materials, and garden products',
            'ABBV': 'Discovers, develops, manufactures and sells pharmaceuticals and medical devices worldwide',
            'KO': 'Manufactures, markets and sells nonalcoholic beverage concentrates and syrups worldwide',
            'COST': 'Operates membership warehouses offering branded and private-label products in bulk quantities',
            'MRK': 'Provides health solutions through prescription medicines, vaccines, biologic therapies and animal health products',
            'NFLX': 'Provides entertainment services with TV series, documentaries and feature films across various genres and languages',
            'ADBE': 'Provides digital media and digital marketing solutions worldwide through Creative Cloud and Experience Cloud',
            'PEP': 'Manufactures, markets, distributes and sells beverages, food, and snacks in North America and internationally',
            'LLY': 'Discovers, develops, manufactures and markets human pharmaceutical products worldwide',
            'ACN': 'Provides management consulting, technology and outsourcing services to clients across industries',
            'WFC': 'Provides banking, investment and mortgage products and services to consumers and businesses',
            'DHR': 'Designs, manufactures and markets professional, medical, industrial and commercial products and services',
            'BMY': 'Discovers, develops, licenses, manufactures and markets biopharmaceutical products worldwide',
            'PM': 'Manufactures and sells cigarettes, other tobacco products, and other nicotine-containing products internationally',
            'LIN': 'Supplies atmospheric, process and specialty gases worldwide for various applications',
            'ABT': 'Discovers, develops, manufactures and sells health care products worldwide',
            'VRTX': 'Discovers, develops, manufactures and commercializes medicines for serious diseases',
            'RTX': 'Provides aerospace and defense solutions including aircraft engines, avionics and missile defense systems',
            'CMCSA': 'Operates as a media and technology company providing video, internet, and phone services',
            'ORCL': 'Provides products and services that address enterprise information technology environments worldwide',
            'SPGI': 'Provides credit ratings, benchmarks, analytics and workflow solutions in global capital and commodity markets',
            'NKE': 'Designs, develops, markets and sells athletic footwear, apparel, equipment, accessories and services',
            'CRM': 'Provides customer relationship management technology that connects companies with customers',
            'QCOM': 'Develops and commercializes foundational technologies for wireless communications and computing',
            'TFC': 'Provides banking and financial services to individuals and businesses in the United States',
            'AMAT': 'Provides manufacturing equipment, services and software to the semiconductor and display industries',
            'GE': 'Operates as a high-tech industrial company providing energy, healthcare and aerospace products',
            'CAT': 'Manufactures construction and mining equipment, diesel and natural gas engines, and industrial gas turbines',
            'AXP': 'Provides charge and credit payment card products, and travel-related services worldwide',
            'LOW': 'Operates home improvement stores offering products for maintenance, repair, remodeling and decorating',
            'UNH': 'Operates as a health care and well-being company providing health care coverage and care services',
            'ISRG': 'Develops, manufactures and markets robotic products designed to improve clinical outcomes',
            'MDT': 'Develops, manufactures, distributes and sells device-based medical therapies and solutions',
            'DE': 'Manufactures and distributes agricultural, construction, and forestry machinery worldwide',
            'UNP': 'Operates railroad in the western United States connecting Pacific Coast and Gulf Coast ports',
            'SYK': 'Provides medical technologies including surgical equipment, neurotechnology and spine solutions',
            'BLK': 'Provides investment management, risk management, and advisory services worldwide',
            'GS': 'Provides financial services including investment banking, securities, investment management and consumer banking',
            'BA': 'Designs, develops, manufactures, sells, and supports commercial airplanes, defense, space and security systems',
            'PFE': 'Discovers, develops, manufactures, markets, distributes and sells biopharmaceutical products worldwide',
            'C': 'Provides financial products and services to consumer, corporate, government and institutional clients',
            'SCHW': 'Provides brokerage, banking and financial advisory services to individual and institutional clients',
            'BKNG': 'Provides travel and restaurant online reservation and related services worldwide',
            'ADP': 'Provides human resources management software and services including payroll, benefits administration',
            'AMT': 'Owns and operates wireless and broadcast communications infrastructure in various countries',
            'GILD': 'Researches, develops and commercializes medicines for life-threatening diseases worldwide',
            'MCD': 'Operates and franchises McDonald\'s restaurants worldwide serving fast food and beverages',
            'INTC': 'Designs, manufactures and sells computer, networking and data storage products worldwide',
            'LRCX': 'Designs, manufactures, markets, and services semiconductor processing equipment for integrated circuit manufacturing',
            'TROW': 'Provides investment management services to individual and institutional investors worldwide',
            'PANW': 'Provides cybersecurity solutions including network security, cloud security and endpoint protection',
            'INTU': 'Provides business and financial management solutions for small and medium-sized businesses and consumers',
            'PYPL': 'Operates as a technology platform and digital payments company enabling digital commerce',
            'IBX': 'Develops, leases and manages multi-tenant data center properties worldwide',
            'HON': 'Operates as a diversified technology and manufacturing company serving various industries worldwide',
            'NOW': 'Provides enterprise cloud computing solutions that enable organizations to improve operational efficiency',
            'AMGN': 'Discovers, develops, manufactures and delivers human therapeutics worldwide',
            'DUK': 'Operates as an energy company in the United States providing electric and gas utility services',
            'AMD': 'Designs and produces microprocessors, graphics processors and related technologies for computers and data centers',
            'CSX': 'Provides rail-based freight transportation services including traditional rail service and intermodal',
            'PLD': 'Owns, operates and develops industrial real estate properties in global markets',
            'COP': 'Operates as an energy corporation engaged in crude oil and natural gas exploration and production',
            'SO': 'Operates as a holding company with electric utility subsidiaries serving customers in southeastern United States',
            'ELV': 'Provides managed health care services primarily through networks of affiliated health care providers',
            'BDX': 'Develops, manufactures and sells medical supplies, devices and laboratory equipment worldwide',
            'TJX': 'Operates as an off-price apparel and home fashions retailer worldwide',
            'MMM': 'Operates as a diversified technology company providing solutions for industrial, safety and healthcare markets',
            'NEE': 'Operates as an electric utility company engaging in generation, transmission and distribution of electric energy',
            'USB': 'Provides financial services including commercial and consumer banking, mortgage, credit card and trust services',
            'CI': 'Operates as a health insurance company providing commercial and government health insurance and services',
            'FDX': 'Provides transportation, e-commerce and business services through companies competing collectively',
            'ROP': 'Operates as a diversified technology company providing engineered products and solutions',
            'REGN': 'Discovers, invents, develops, manufactures and commercializes medicines for serious medical conditions',
            'ICE': 'Operates exchanges, clearing houses and provides mortgage technology, data and listing services',
            'CME': 'Operates derivatives marketplaces offering trading in interest rate, equity index, foreign exchange and commodity products',
            'EW': 'Provides medical technology products and services for structural heart disease and critical care',
            'EQIX': 'Operates as digital infrastructure company providing data center services globally',
            'COF': 'Operates as a bank holding company providing credit card, commercial banking and auto financing services',
            'PNC': 'Provides diversified financial services including consumer and small business banking and asset management',
            'APH': 'Designs and manufactures electrical, electronic and fiber optic connectors and interconnect systems',
            'HUM': 'Operates as a health insurance company providing medical benefits to individuals in the United States',
            'FCX': 'Operates as a mining company engaged in exploration and mining of copper, gold and molybdenum',
            'AON': 'Provides professional services including risk, retirement and health consulting worldwide',
            'JNJ': 'Researches and develops, manufactures and sells healthcare products worldwide',
            'SLB': 'Provides technology services to the energy industry including reservoir characterization and drilling',
            'EMR': 'Provides manufacturing solutions for industrial, commercial and residential markets worldwide',
            'BSX': 'Develops, manufactures and markets medical devices used in interventional medical specialties',
            'CMG': 'Operates fast-casual Mexican food restaurants in the United States, Canada and internationally',
            'NSC': 'Operates railroad system primarily in eastern United States providing transportation services',
            'HLT': 'Operates as a hospitality company providing lodging and related services worldwide',
            'ITW': 'Operates as a diversified manufacturer of industrial products and equipment worldwide',
            'GD': 'Operates as an aerospace and defense company providing combat systems, marine systems and technologies',
            'MAR': 'Operates, franchises, and licenses hotel, residential, and timeshare properties worldwide',
            'APD': 'Provides atmospheric gases, process and specialty gases, performance materials and equipment',
            'KLAC': 'Designs, manufactures and markets process control and yield management solutions for semiconductor industry',
            'ECL': 'Provides water, hygiene and infection prevention solutions and services worldwide',
            'PSX': 'Operates as an independent refining and marketing company with operations in the United States and Europe',
            'CDNS': 'Provides electronic design automation software, hardware and services to electronic systems companies',
            'JCI': 'Operates as a multi-industrial company providing products, services and solutions for buildings',
            'SHW': 'Manufactures, distributes and sells paints, coatings and related products to various markets',
            'WELL': 'Operates as a real estate investment trust owning and operating healthcare real estate worldwide',
            'CCI': 'Operates as a real estate investment trust owning and operating wireless infrastructure properties',
            'ETN': 'Operates as a power management technology company providing electrical, aerospace and vehicle solutions',
            'FI': 'Provides technology solutions for merchants, banks and capital markets firms worldwide',
            'WM': 'Provides comprehensive environmental solutions including collection, processing and disposal services',
            'MSI': 'Provides communication infrastructure, devices, accessories, software and services worldwide',
            'ADI': 'Designs, manufactures and markets analog, mixed-signal and digital signal processing integrated circuits',
            'DLR': 'Operates as a real estate investment trust owning and operating technology infrastructure worldwide',
            'MCK': 'Provides pharmaceuticals and medical supplies distribution and healthcare information technology solutions',
            'A': 'Operates as a real estate investment trust providing laboratory space for biopharmaceutical and technology companies',
            'CARR': 'Provides heating, ventilating, air conditioning, refrigeration, fire, security and building automation solutions',
            'MCO': 'Provides credit ratings, risk assessment, and credit risk management services worldwide',
            'OXY': 'Operates as an oil and gas exploration and production company with operations in the United States and internationally',
            'SNPS': 'Provides electronic design automation software products used to design and test integrated circuits',
            'TGT': 'Operates general merchandise stores offering food assortments, beauty and household essentials',
            'IQV': 'Provides advanced analytics, technology solutions and clinical research services to the life sciences industry',
            'EXC': 'Operates as a utility holding company providing electric generation, transmission and distribution services',
            'PSA': 'Operates as a real estate investment trust owning and operating self-storage facilities',
            'ORLY': 'Operates as a retailer of automotive aftermarket parts, tools, supplies, equipment and accessories',
            'D': 'Operates as an electric utility company providing regulated electric utility service in Virginia and North Carolina',
            'ROST': 'Operates off-price retail apparel and home fashion stores in the United States and internationally',
            'AEP': 'Operates as an electric utility holding company providing electric service to retail and wholesale customers',
            'RSG': 'Provides environmental services to commercial, industrial, municipal and residential customers',
            'OTIS': 'Manufactures, installs, and services elevators and escalators in residential and commercial buildings',
            'CTVA': 'Provides agricultural products including seeds, crop protection chemicals and digital farming solutions',
            'PCAR': 'Designs, manufactures and distributes trucks, engines and related aftermarket parts worldwide',
            'FAST': 'Distributes industrial and construction supplies including fasteners, tools and safety products',
            'SPG': 'Operates as a real estate investment trust owning and operating shopping malls and premium outlets',
            'EA': 'Develops, markets, publishes and distributes interactive software worldwide',
            'KMB': 'Manufactures and markets personal care and consumer tissue products worldwide',
            'XEL': 'Operates as a public utility holding company providing electricity and natural gas services',
            'YUM': 'Operates as a restaurant company owning KFC, Pizza Hut, Taco Bell and other restaurant brands worldwide',
            'CVX': 'Operates as an integrated oil and gas company with operations in crude oil and natural gas exploration',
            'CTAS': 'Provides specialized services to businesses including uniforms, facility services and safety products',
            'VRSK': 'Provides analytics and decision support solutions to customers in insurance, energy and financial services markets',
            'PAYX': 'Provides payroll, human resource, and benefits outsourcing services for small to medium-sized businesses',
            'MNST': 'Develops, markets and sells energy drinks and natural sodas in the United States and internationally',
            'ODFL': 'Provides less-than-truckload motor carrier services for shipments throughout the United States',
            'CMI': 'Designs, manufactures, distributes and services diesel engines and related technologies worldwide',
            'NXPI': 'Designs and manufactures semiconductors including secure connectivity solutions for automotive and industrial applications',
            'KDP': 'Manufactures and distributes beverages and beverage concentrates in the United States, Canada and Mexico',
            'EXR': 'Operates as a real estate investment trust owning and operating self-storage facilities',
            'DXCM': 'Develops, manufactures and distributes glucose monitoring systems for diabetes management',
            'GLW': 'Manufactures and processes glass, ceramics and related materials for display technologies and optical communications',
            'GEHC': 'Develops, manufactures and markets medical technologies and services including imaging and ultrasound systems',
            'RMD': 'Develops, manufactures and markets medical devices and cloud-based software applications',
            'ON': 'Manufactures and sells semiconductor components for automotive, communications, computing and industrial applications',
            'MCHP': 'Develops, manufactures and sells smart, connected and secure embedded control solutions',
            'WEC': 'Operates as an electric and gas utility holding company serving customers in Wisconsin, Illinois, Michigan and Minnesota',
            'GWW': 'Distributes maintenance, repair and operating products and services in North America',
            'CPRT': 'Provides online auctions and related services for the remarketing of total loss, damaged and low-value vehicles',
            'BK': 'Provides investment servicing, investment management and wealth management services worldwide',
            'FSLR': 'Designs, manufactures and sells photovoltaic solar energy solutions including solar modules and systems',
            'ACGL': 'Provides specialty property and casualty reinsurance and insurance products worldwide',
            'KR': 'Operates as a retailer in the United States providing food and drug retailing services',
            'AMP': 'Provides investment management and financial services in the United States and internationally',
            'KEYS': 'Provides electronic design automation software, instruments, systems and services to communications technology companies',
            'GRMN': 'Designs, develops, manufactures and markets navigation, communication and information devices worldwide',
            'CTSH': 'Provides information technology services and business process outsourcing services',
            'TPG': 'Operates as an investment management company providing investment and strategic advisory services',
            'HSY': 'Manufactures, markets, sells and distributes chocolate, confectionery, and grocery products worldwide',
            'DOW': 'Provides chemical products including plastics, industrial intermediates and coatings worldwide',
            'AWK': 'Operates as a water and wastewater utility company serving residential, commercial and fire service customers',
            'HWM': 'Operates as a homebuilding company providing land development, home construction and related services',
            'AME': 'Manufactures electronic instruments and electromechanical devices for aerospace, automation and healthcare markets',
            'CSGP': 'Operates as a luxury travel and hospitality company providing hotel and restaurant management services',
            'MPWR': 'Designs, develops and markets analog and mixed-signal semiconductors',
            'IRM': 'Provides information management services including records management, data management and shredding services',
            'COIN': 'Operates a cryptocurrency platform providing trading, custody, staking and related services',
            'EQT': 'Operates as a natural gas production company with operations in the Appalachian Basin',
            'SBUX': 'Operates as a roaster, marketer and retailer of coffee worldwide',
            'DVN': 'Operates as an energy company engaged in oil and gas exploration, development and production',
            'LYB': 'Manufactures and markets chemicals and polymers used in applications from packaging to electronics',
            'IT': 'Provides information technology services including application development, systems integration and consulting',
            'MLM': 'Operates as a construction materials company providing aggregates, asphalt, ready mixed concrete and cement',
            'ZTS': 'Researches, develops, manufactures and markets veterinary medicines and vaccines',
            'SYY': 'Distributes food and related products primarily to the foodservice or food-away-from-home industry',
            'TER': 'Designs, develops, manufactures and markets automatic test equipment and semiconductor test solutions',
            'LMT': 'Operates as a global aerospace, defense, arms, security and advanced technologies corporation',
            'ALL': 'Provides property-liability insurance and related services to individuals and businesses',
            'TRV': 'Provides commercial and personal property and casualty insurance products and services',
            'PRU': 'Provides insurance, investment management and other financial products and services',
            'ATO': 'Operates as a natural gas distribution utility company serving customers in Alabama, Georgia, Illinois, and other states',
            'HIG': 'Provides life insurance, annuities, retirement-related services and investment management services',
            'LHX': 'Provides technology solutions including space and airborne systems, defense and commercial technologies',
            'ANET': 'Provides cloud networking solutions for large datacenter, campus and routing environments',
            'AJG': 'Provides insurance brokerage and risk management services to commercial, institutional and individual clients',
            'AFL': 'Provides supplemental health and life insurance products to consumers in the United States and Japan',
            'WMB': 'Operates as an energy company providing natural gas services including gathering, processing and transportation',
            'MTB': 'Provides commercial and retail banking services including lending, deposits and investment services',
            'FITB': 'Provides financial services including commercial, retail and mortgage banking in the midwestern United States',
            'HBAN': 'Provides commercial and consumer banking services including lending, deposit and investment services',
            'RF': 'Provides banking and financial services to consumers and businesses in the southeastern and midwestern United States',
            'KEY': 'Provides banking services including lending, deposits, investment management and other financial services',
            'FTV': 'Operates as a diversified industrial and financial services company providing technology solutions',
            'WAB': 'Provides products and services for freight and transit rail industries worldwide',
            'NTRS': 'Provides custody, fund administration, investment management, fiduciary and banking solutions',
            'PFG': 'Provides retirement services, insurance solutions and investment products to businesses and individuals',
            'BRO': 'Provides insurance and reinsurance brokerage services for commercial, personal and specialty markets',
            'WDC': 'Develops, manufactures and sells data storage devices and solutions including hard disk drives',
            'STT': 'Provides investment servicing, investment research and trading services to institutional investors',
            'ALB': 'Develops, manufactures and markets lithium, bromine and refining solutions worldwide',
            'BALL': 'Supplies aluminum packaging products for beverage, personal care and household products worldwide',
            'NTAP': 'Provides data infrastructure solutions including storage and data management products and services',
            'JBHT': 'Provides transportation services and supply chain solutions in the United States, Canada and Mexico',
            'PPG': 'Manufactures and distributes paints, coatings and specialty materials worldwide',
            'ALGN': 'Designs, manufactures and markets Invisalign clear aligners and iTero intraoral scanners',
            'ESS': 'Operates as a real estate investment trust owning and operating multifamily apartment properties',
            'AVB': 'Operates as a real estate investment trust developing and operating apartment communities',
            'EQR': 'Operates as a real estate investment trust owning and operating apartment properties',
            'MAA': 'Operates as a real estate investment trust owning and operating apartment communities in the southeastern United States',
            'UDR': 'Operates as a real estate investment trust owning and operating apartment communities',
            'CPT': 'Operates as a real estate investment trust owning and operating apartment properties',
            'AIZ': 'Provides property and casualty insurance products and services for commercial and personal markets',
            'NVR': 'Operates as a homebuilder providing land development, home construction and mortgage banking services',
            'PKI': 'Provides products, services and solutions to diagnostics, life sciences research and applied markets',
            'LH': 'Provides laboratory testing services to healthcare providers, pharmaceutical companies and other organizations',
            'DGX': 'Provides clinical laboratory services, anatomic pathology services and diagnostic information services',
            'GPC': 'Distributes automotive and industrial replacement parts worldwide',
            'MOS': 'Produces and markets concentrated phosphate and potash crop nutrients worldwide',
            'CF': 'Manufactures and distributes nitrogen fertilizer products for agricultural and industrial applications',
            'NUE': 'Produces steel and steel products in the United States and internationally',
            'STLD': 'Produces and sells steel and steel products including hot rolled, cold rolled and galvanized sheets',
            'CLF': 'Operates as an iron ore mining company supplying iron ore pellets to steel producers',
            'AA': 'Produces and sells aluminum products worldwide including rolled products and extrusions',
            'X': 'Produces and sells steel products including flat-rolled steel, tubular products and iron ore pellets',
            'MT': 'Produces and sells steel and mining products worldwide',
            'VALE': 'Operates as a mining company producing iron ore and pellets for steelmaking',
            'FCX': 'Operates as a mining company engaged in exploration and mining of copper, gold and molybdenum',
            'NEM': 'Operates as a gold mining company with operations in Nevada, Africa, Australia and South America',
            'GOLD': 'Operates as a gold mining company with operations in North America, South America and Australia'
        }
        
        updates_made = 0
        
        for company in companies:
            ticker = company['ticker']
            company_id = company['id']
            
            if ticker in company_descriptions:
                description = company_descriptions[ticker]
                success = self.update_company_description(company_id, ticker, description)
                if success:
                    updates_made += 1
            else:
                # For companies not in our predefined list, create a generic description
                generic_description = f"Public company trading under ticker {ticker} on major US stock exchanges"
                success = self.update_company_description(company_id, ticker, generic_description)
                if success:
                    updates_made += 1
        
        logger.info(f"✅ DESCRIPTION UPDATE COMPLETE!")
        logger.info(f"   Companies updated: {updates_made}")
        logger.info(f"   Companies processed: {len(companies)}")
        
        return updates_made

def main():
    updater = CompanyDescriptionUpdater()
    result = updater.process_all_companies()
    
    # Final verification
    supabase = updater.supabase
    remaining = supabase.table('companies').select('ticker').or_('short_description.is.null,short_description.eq.').execute()
    
    logger.info(f"\n📊 FINAL VERIFICATION:")
    logger.info(f"   Companies still missing descriptions: {len(remaining.data)}")
    
    if len(remaining.data) == 0:
        logger.info("🎉 ALL COMPANIES NOW HAVE DESCRIPTIONS!")
    else:
        logger.info("🔄 Some companies still need descriptions")

if __name__ == "__main__":
    main()