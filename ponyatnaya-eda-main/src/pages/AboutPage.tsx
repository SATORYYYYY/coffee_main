import React from 'react';
import { motion } from 'framer-motion';
import { Clock } from 'lucide-react';
import YandexReviews from '../components/YandexReviews';

const AboutPage: React.FC = () => {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: { staggerChildren: 0.2 },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 30 },
    visible: { opacity: 1, y: 0 },
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5 }}
      className="bg-white"
    >
      {/* Hero секция */}
      <section className="relative bg-gradient-to-r from-red-700 to-red-900 text-white py-20">
        <div className="absolute inset-0 bg-black/40" />
        <div className="container mx-auto px-4 relative z-10">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="max-w-3xl mx-auto text-center"
          >
            <h1 className="text-4xl md:text-5xl font-bold mb-6">О нас</h1>
            <p className="text-xl md:text-2xl">
              Когда вкусно — всё понятно.
            </p>
          </motion.div>
        </div>
      </section>

      {/* Наша философия */}
      <section className="py-16 bg-white">
        <div className="container mx-auto px-4">
          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            className="grid md:grid-cols-2 gap-12 items-center"
          >
            <motion.div variants={itemVariants}>
              <h2 className="text-3xl font-bold text-gray-800 mb-6">Наша философия</h2>
              <p className="text-gray-600 text-lg mb-4">
                «Понятная Еда» — это современное кафе домашней кухни, где всё сделано просто и честно.
              </p>
              <p className="text-gray-600 text-lg mb-4">
                Мы верим, что вкусная еда не должна быть сложной в приготовлении или недоступной.
                Каждый день мы готовим блюда, знакомые каждому с детства: горячие супы, домашние
                гарниры, свежие салаты, ароматную выпечку и хороший кофе.
              </p>
              <p className="text-gray-600 text-lg mb-4">
                Мы создаём место, куда можно прийти всей семьёй, быстро пообедать с коллегами,
                встретиться с друзьями или просто сделать небольшой перерыв в течение рабочего дня.
              </p>
              <p className="text-gray-600 text-lg mb-4">
                Для нас главное — качество продуктов, свежесть блюд, уютная атмосфера и искреннее
                отношение к каждому гостю.
              </p>
              <p className="text-gray-800 text-lg font-semibold">
                Потому что когда вкусно — всё понятно.
              </p>
            </motion.div>
            <motion.div variants={itemVariants} className="relative">
              <img
                src="https://images.pexels.com/photos/1267320/pexels-photo-1267320.jpeg?auto=compress&cs=tinysrgb&w=800"
                alt="Понятная Еда"
                className="rounded-lg shadow-xl w-full"
              />
              <div className="absolute inset-0 bg-gradient-to-tr from-red-600/20 to-transparent rounded-lg" />
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Время работы */}
      <section className="py-16 bg-gray-50">
        <div className="container mx-auto px-4">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="max-w-2xl mx-auto text-center"
          >
            <div className="w-16 h-16 bg-red-600 rounded-full flex items-center justify-center mx-auto mb-6">
              <Clock size={32} className="text-white" />
            </div>
            <h2 className="text-3xl font-bold text-gray-800 mb-8">Время работы</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <div className="bg-white rounded-lg p-6 shadow-md">
                <div className="text-gray-500 mb-1">Будние дни</div>
                <div className="text-2xl font-bold text-red-600">с 8 до 21</div>
              </div>
              <div className="bg-white rounded-lg p-6 shadow-md">
                <div className="text-gray-500 mb-1">Выходные</div>
                <div className="text-2xl font-bold text-red-600">с 10 до 21</div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Отзывы */}
      <section className="py-16 bg-white">
        <div className="container mx-auto px-4">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-12"
          >
            <h2 className="text-3xl font-bold text-gray-800 mb-4">Что говорят наши гости</h2>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <YandexReviews />
          </motion.div>
        </div>
      </section>

      {/* Присоединяйтесь */}
      <section className="py-16 bg-red-600 text-white">
        <div className="container mx-auto px-4 text-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold mb-4">Заходите в «Понятную Еду»</h2>
            <p className="text-xl mb-8 max-w-2xl mx-auto">
              Загляните в меню и выберите то, что хочется именно сегодня.
            </p>
            <a
              href="/catalog"
              className="inline-block bg-white text-red-600 px-8 py-4 rounded-lg font-semibold text-lg hover:bg-gray-100 transition-colors"
            >
              Перейти в меню
            </a>
          </motion.div>
        </div>
      </section>
    </motion.div>
  );
};

export default AboutPage;
